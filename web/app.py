from datetime import date, datetime, timedelta
import json
import logging
import os
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlencode

os.environ.setdefault("STREAMLIT_LOG_LEVEL", "error")
try:
    import streamlit.logger  # noqa: F401
except Exception:
    pass

for _st_logger in (
    "streamlit",
    "streamlit.runtime",
    "streamlit.runtime.caching",
    "streamlit.runtime.caching.cache_data_api",
    "streamlit.runtime.scriptrunner_utils",
    "streamlit.runtime.scriptrunner_utils.script_run_context",
):
    logging.getLogger(_st_logger).setLevel(logging.ERROR)

from fastapi import FastAPI, Form, Query, Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import pandas as pd
import plotly
from starlette.middleware.sessions import SessionMiddleware

import db_manager
from views.tab_calendario import render_month_calendar_html
from views.tab_config import aplicar_transferencia_slot, formatar_nome_exibicao
from web import charts, data_engine

BASE_DIR = Path(__file__).resolve().parent
PLOTLY_JS_PATH = Path(plotly.__file__).resolve().parent / "package_data" / "plotly.min.js"

# Estado de rascunho da escala (por matrícula ADM) e overrides de e-mail por sessão
_ADMIN_SLOTS_DRAFT: dict[str, dict[str, list[str]]] = {}
_EMAIL_OVERRIDES: dict[str, dict[str, dict]] = {}

app = FastAPI(title="Centro de Controle da Programação")
app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv("CCP_SESSION_SECRET", "ccp-local-session-secret-key"),
    same_site="lax",
)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def get_current_user(request: Request) -> dict | None:
    user = request.session.get("user")
    if user:
        return user
    token = request.cookies.get("control_token")
    if token:
        try:
            user_data = db_manager.validar_token_sessao(token)
            if user_data:
                user = {
                    "matricula": user_data[0],
                    "nome": user_data[1],
                    "nivel": user_data[2],
                    "senha_provisoria": bool(user_data[3]),
                }
                request.session["user"] = user
                return user
        except Exception:
            pass
    return None


def _require_user_htmx(request: Request) -> tuple[dict | None, HTMLResponse | None]:
    user = get_current_user(request)
    if not user:
        return None, HTMLResponse(status_code=401, headers={"HX-Redirect": "/login"})
    if user.get("senha_provisoria"):
        return None, HTMLResponse(status_code=403, headers={"HX-Redirect": "/trocar-senha"})
    return user, None


def _allowed_tabs(nivel: str) -> list[tuple[str, str]]:
    if nivel in ("Gerencial", "ADM"):
        tabs = [
            ("calendario", "📅 Calendário"),
            ("relatorios", "📊 Relatórios"),
            ("malha", "🏙️ Visão por Malha"),
            ("regiao", "🗺️ Visão por Região"),
            ("detalhes", "📋 Dados Detalhados"),
        ]
    elif nivel == "SubGerencial":
        tabs = [
            ("calendario", "📅 Calendário"),
            ("malha", "🏙️ Visão por Malha"),
            ("regiao", "🗺️ Visão por Região"),
            ("detalhes", "📋 Dados Detalhados"),
        ]
    else:
        tabs = [
            ("calendario", "📅 Calendário"),
            ("detalhes", "📋 Dados Detalhados"),
        ]
    if nivel == "ADM":
        tabs.append(("config", "⚙️ Configurações"))
    return tabs


def _get_email_overrides(matricula: str) -> dict:
    return _EMAIL_OVERRIDES.get(matricula, {"map_email_decp": {}, "map_email_urgencia": {}})


def _badge_class(nivel: str) -> str:
    if nivel == "ADM":
        return "badge-adm"
    if nivel == "Gerencial":
        return "badge-gerencial"
    if nivel == "SubGerencial":
        return "badge-subgerencial"
    return "badge-usuario"


# --- Infra / Assets ---
@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/plotly.min.js")
async def plotly_js():
    return FileResponse(
        str(PLOTLY_JS_PATH),
        media_type="application/javascript",
        headers={"Cache-Control": "public, max-age=86400"},
    )


# --- Autenticação & Recuperação de Senha ---
@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    user = get_current_user(request)
    if user:
        return RedirectResponse(url="/trocar-senha" if user.get("senha_provisoria") else "/", status_code=303)
    return templates.TemplateResponse(request, "login.html", {"title": "CCP - Login", "error": None})


@app.post("/login", response_class=HTMLResponse)
async def login_submit(request: Request, matricula: str = Form(...), password: str = Form(...)):
    mat_clean = matricula.strip()
    user_row = db_manager.verificar_login(mat_clean, password)
    if not user_row:
        is_code = False
        try:
            is_code = db_manager.verificar_se_codigo_recuperacao(mat_clean, password)
        except Exception:
            pass
        ctx: dict[str, str | None] = {"title": "CCP - Login", "matricula": mat_clean, "error": None, "warning": None}
        if is_code:
            ctx["warning"] = "O código de 6 dígitos recebido por e-mail é um código de validação, não sua senha. Clique em 'Esqueci minha senha' abaixo."
        else:
            ctx["error"] = "Credenciais inválidas."
        return templates.TemplateResponse(request, "login.html", ctx, status_code=401)

    user = {
        "matricula": user_row[0],
        "nome": user_row[1],
        "nivel": user_row[2],
        "senha_provisoria": bool(user_row[3]),
    }
    request.session["user"] = user
    target_url = "/trocar-senha" if user["senha_provisoria"] else "/"
    resp = RedirectResponse(url=target_url, status_code=303)
    try:
        tok = db_manager.gerar_token_sessao(user["matricula"])
        if tok:
            resp.set_cookie("control_token", tok, max_age=2592000, httponly=True, samesite="lax")
    except Exception:
        pass
    return resp


@app.post("/logout")
async def logout(request: Request):
    tok = request.cookies.get("control_token")
    if tok:
        try:
            db_manager.remover_sessao(tok)
        except Exception:
            pass
    request.session.clear()
    resp = RedirectResponse(url="/login", status_code=303)
    resp.delete_cookie("control_token")
    return resp


@app.get("/trocar-senha", response_class=HTMLResponse)
async def change_pwd_page(request: Request):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    return templates.TemplateResponse(request, "change_password.html", {"title": "Atualização de Segurança", "error": None})


@app.post("/trocar-senha", response_class=HTMLResponse)
async def change_pwd_submit(request: Request, new_pwd: str = Form(...), conf_pwd: str = Form(...)):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    if len(new_pwd) < 4:
        return templates.TemplateResponse(request, "change_password.html", {"error": "A senha deve ter pelo menos 4 caracteres."}, status_code=400)
    if new_pwd != conf_pwd:
        return templates.TemplateResponse(request, "change_password.html", {"error": "As senhas não coincidem."}, status_code=400)
    if db_manager.atualizar_senha(user["matricula"], new_pwd):
        user["senha_provisoria"] = False
        request.session["user"] = user
        return RedirectResponse(url="/", status_code=303)
    return templates.TemplateResponse(request, "change_password.html", {"error": "Erro ao atualizar senha no banco."}, status_code=500)


@app.get("/auth/forgot", response_class=HTMLResponse)
async def forgot_modal(request: Request):
    return templates.TemplateResponse(
        request,
        "partials/forgot_password_modal.html",
        {"mode": "email", "step": 1, "matricula": ""},
    )


@app.post("/auth/forgot/send-code", response_class=HTMLResponse)
async def forgot_send_code(request: Request, matricula: str = Form(...)):
    ok, msg, email_mask = db_manager.solicitar_codigo_recuperacao(matricula.strip())
    if ok:
        return templates.TemplateResponse(
            request,
            "partials/forgot_password_modal.html",
            {"mode": "email", "step": 2, "matricula": matricula.strip(), "email_mask": email_mask},
        )
    return templates.TemplateResponse(
        request,
        "partials/forgot_password_modal.html",
        {"mode": "email", "step": 1, "matricula": matricula.strip(), "msg_err": f"{msg} Se estiver em Home Office, use a aba 'Validação Cadastral'."},
    )


@app.post("/auth/forgot/verify-code", response_class=HTMLResponse)
async def forgot_verify_code(
    request: Request,
    matricula: str = Form(...),
    codigo: str = Form(...),
    nova_senha: str = Form(...),
    conf_senha: str = Form(...),
):
    if len(nova_senha) < 4 or nova_senha != conf_senha:
        err = "A senha deve ter pelo menos 4 caracteres." if len(nova_senha) < 4 else "As senhas não coincidem."
        return templates.TemplateResponse(
            request,
            "partials/forgot_password_modal.html",
            {"mode": "email", "step": 2, "matricula": matricula, "msg_err": err},
        )
    ok, msg = db_manager.validar_e_redefinir_senha_recuperacao(matricula.strip(), codigo.strip(), nova_senha)
    if ok:
        return templates.TemplateResponse(
            request,
            "partials/forgot_password_modal.html",
            {"mode": "email", "step": 1, "msg_ok": "Senha atualizada com sucesso! Feche esta janela e faça o login."},
        )
    return templates.TemplateResponse(
        request,
        "partials/forgot_password_modal.html",
        {"mode": "email", "step": 2, "matricula": matricula, "msg_err": msg},
    )


@app.post("/auth/forgot/cadastral", response_class=HTMLResponse)
async def forgot_cadastral(
    request: Request,
    matricula: str = Form(...),
    email: str = Form(...),
    nova_senha: str = Form(...),
    conf_senha: str = Form(...),
):
    if len(nova_senha) < 4 or nova_senha != conf_senha:
        err = "A senha deve ter pelo menos 4 caracteres." if len(nova_senha) < 4 else "As senhas não coincidem."
        return templates.TemplateResponse(
            request,
            "partials/forgot_password_modal.html",
            {"mode": "cadastral", "step": 1, "matricula": matricula, "msg_err": err},
        )
    ok, msg = db_manager.validar_desafio_cadastral_e_redefinir_senha(matricula.strip(), email.strip(), nova_senha)
    ctx = {"mode": "cadastral", "step": 1, "matricula": matricula}
    if ok:
        ctx["msg_ok"] = f"{msg} Feche esta janela e faça login."
    else:
        ctx["msg_err"] = msg
    return templates.TemplateResponse(request, "partials/forgot_password_modal.html", ctx)


# --- Shell Principal e KPIs ---
@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    if user.get("senha_provisoria"):
        return RedirectResponse(url="/trocar-senha", status_code=303)

    bundle = data_engine.get_dataset()
    tabs = _allowed_tabs(user["nivel"])
    if bundle.df is None or bundle.df.empty:
        return templates.TemplateResponse(
            request,
            "index.html",
            {
                "title": "Centro de Controle da Programação",
                "user": user,
                "offline_error": True,
                "can_run_extractor": os.path.exists("extrator_demanda.py") and db_manager.is_server_mode(),
                "data_extracao_str": "N/A",
                "tabs": tabs,
                "active_tab": "calendario",
                "cards": [],
            },
        )

    kpi_res = data_engine.compute_filtered_and_kpis(
        bundle, user, email_overrides=_get_email_overrides(user["matricula"])
    )
    data_str = bundle.data_extracao.strftime("%d/%m/%Y %H:%M") if bundle.data_extracao else "N/A"
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "title": "Centro de Controle da Programação",
            "user": user,
            "offline_error": False,
            "data_extracao_str": data_str,
            "tabs": tabs,
            "active_tab": tabs[0][0],
            "cards": kpi_res["cards"],
        },
    )


@app.post("/refresh", response_class=HTMLResponse)
async def refresh_data(request: Request):
    user, err = _require_user_htmx(request)
    if err is not None or user is None:
        return err or HTMLResponse(status_code=401)
    data_engine.invalidate_cache()
    bundle = data_engine.get_dataset(force_refresh=True)
    kpi_res = data_engine.compute_filtered_and_kpis(
        bundle, user, email_overrides=_get_email_overrides(user["matricula"])
    )
    data_str = bundle.data_extracao.strftime("%d/%m/%Y %H:%M") if bundle.data_extracao else "N/A"
    html_kpis = templates.get_template("partials/kpis_bar.html").render(cards=kpi_res["cards"])
    oob = f'<span id="last-update-txt" hx-swap-oob="true">{data_str}</span>'
    return HTMLResponse(html_kpis + oob, headers={"HX-Trigger": "ccpRefreshed"})


@app.post("/run-extractor", response_class=HTMLResponse)
async def run_extractor(request: Request):
    user, err = _require_user_htmx(request)
    if err is not None or user is None:
        return err or HTMLResponse(status_code=401)
    if not (os.path.exists("extrator_demanda.py") and db_manager.is_server_mode()):
        return HTMLResponse('<div class="alert alert-err">Extrator não disponível neste modo.</div>', status_code=403)
    try:
        subprocess.run([sys.executable, "extrator_demanda.py"], check=True, timeout=180)
        data_engine.invalidate_cache()
        return HTMLResponse('<div class="alert alert-ok">Extração finalizada com sucesso! <a href="/">Recarregar painel</a></div>')
    except Exception as e:
        return HTMLResponse(f'<div class="alert alert-err">Erro ao executar extrator: {e}</div>', status_code=500)


@app.get("/partials/kpis", response_class=HTMLResponse)
async def partials_kpis(request: Request):
    user, err = _require_user_htmx(request)
    if err is not None or user is None:
        return err or HTMLResponse(status_code=401)
    bundle = data_engine.get_dataset()
    kpi_res = data_engine.compute_filtered_and_kpis(
        bundle, user, email_overrides=_get_email_overrides(user["matricula"])
    )
    return templates.TemplateResponse(request, "partials/kpis_bar.html", {"cards": kpi_res["cards"]})


def _build_kpi_query(
    start_date: date | None = None,
    end_date: date | None = None,
    regioes: list[str] | None = None,
    resp: str | list[str] | None = None,
) -> str:
    params: list[tuple[str, str]] = []
    if start_date:
        params.append(("dt_ini", start_date.isoformat()))
    if end_date:
        params.append(("dt_fim", end_date.isoformat()))
    if resp:
        resp_list = [resp] if isinstance(resp, str) else list(resp)
        for rp in resp_list:
            if rp and rp not in ("Todos", "Todos (Visão Global)"):
                params.append(("resp", rp))
    for r in (regioes or []):
        if r and r not in ("Todas", "Todas (Visão Global)"):
            params.append(("regioes", r))
    return ("?" + urlencode(params)) if params else ""


def _render_kpis_oob(
    bundle: data_engine.DatasetBundle,
    user: dict,
    start_date: date | None = None,
    end_date: date | None = None,
    regioes: list[str] | None = None,
    resp: str | list[str] | None = None,
) -> str:
    kpi_res = data_engine.compute_filtered_and_kpis(
        bundle,
        user,
        start_date=start_date,
        end_date=end_date,
        regiao=regioes or None,
        responsavel=resp or None,
        email_overrides=_get_email_overrides(user["matricula"]),
    )
    q_str = _build_kpi_query(start_date, end_date, regioes, resp)
    inner = templates.get_template("partials/kpis_bar.html").render(cards=kpi_res["cards"], kpi_query=q_str)
    return f'<div id="kpis-container" hx-swap-oob="innerHTML">{inner}</div>'


@app.get("/partials/kpi-modal/{slug}", response_class=HTMLResponse)
async def kpi_modal(
    request: Request,
    slug: str,
    dt_ini: str = Query(default=""),
    dt_fim: str = Query(default=""),
    regioes: list[str] = Query(default=[]),
    resp: list[str] = Query(default=[]),
):
    user, err = _require_user_htmx(request)
    if err is not None or user is None:
        return err or HTMLResponse(status_code=401)
    bundle = data_engine.get_dataset()
    ov = _get_email_overrides(user["matricula"])
    s_dt = date.fromisoformat(dt_ini) if dt_ini else None
    e_dt = date.fromisoformat(dt_fim) if dt_fim else None
    kpi_res = data_engine.compute_filtered_and_kpis(
        bundle,
        user,
        start_date=s_dt,
        end_date=e_dt,
        regiao=regioes or None,
        responsavel=resp or None,
        email_overrides=ov,
    )
    entry = kpi_res["kpi_dfs"].get(slug)
    if not entry:
        return HTMLResponse('<div class="alert alert-warn">KPI não encontrado.</div>', status_code=404)
    kpi_name, df_kpi = entry
    if "Conjunto Restrito" in kpi_name and not df_kpi.empty and "Conjunto" not in df_kpi.columns:
        df_kpi = df_kpi.copy()
        col_alim = next((c for c in df_kpi.columns if "alim" in c.lower()), None)
        col_reg = next((c for c in df_kpi.columns if "regi" in c.lower()), None)
        df_kpi["Conjunto"] = df_kpi.apply(
            lambda r: db_manager.obter_status_restricao_alimentador(
                r.get(col_alim, "") if col_alim else "",
                r.get(col_reg, "") if col_reg else None,
            ),
            axis=1,
        )
    table = data_engine.build_styled_table(df_kpi, bundle.col_situacao, email_overrides=ov, limit=300)
    return templates.TemplateResponse(request, "partials/kpi_modal.html", {"kpi_name": kpi_name, "table": table})


def _build_malha_ctx(df_filtered: pd.DataFrame, col_malha: str | None) -> dict:
    rows = []
    chart_vol = "<p class='alert alert-info'>Sem dados de malha.</p>"
    chart_atr = "<p class='alert alert-info'>Sem dados de atraso.</p>"
    if not df_filtered.empty and col_malha is not None and col_malha in df_filtered.columns:
        mask_ap = (df_filtered["Is_Aprovada"] == True) if "Is_Aprovada" in df_filtered.columns else pd.Series(True, index=df_filtered.index)
        df_mb = df_filtered.assign(Aprov_Atrasada=mask_ap & (df_filtered["Status_Prazo"] == "Atrasada"))
        df_m = df_mb.groupby(col_malha).agg(
            Total=("Status_Prazo", "count"),
            Atrasadas=("Aprov_Atrasada", "sum"),
        ).reset_index()
        df_m["Total"] = pd.to_numeric(df_m["Total"], errors="coerce").fillna(0).astype(int)
        df_m["Atrasadas"] = pd.to_numeric(df_m["Atrasadas"], errors="coerce").fillna(0).astype(int)
        df_m["% Atraso"] = (df_m["Atrasadas"] / df_m["Total"].replace(0, 1) * 100).round(1)
        df_m = df_m.sort_values("Total", ascending=False)
        chart_vol = charts.chart_malha_volume(df_m, col_malha)
        chart_atr = charts.chart_malha_atrasos(df_m, col_malha)
        rows = [
            {
                "malha": r[col_malha],
                "total": int(r["Total"]),
                "atrasadas": int(r["Atrasadas"]),
                "pct": f"{r['% Atraso']:.1f}%",
            }
            for _, r in df_m.iterrows()
        ]
    return {"chart_vol": chart_vol, "chart_atr": chart_atr, "rows": rows}


def _build_regiao_ctx(df_filtered: pd.DataFrame, col_regiao: str | None, selected_regioes: list[str] | None = None) -> dict:
    rows = []
    regioes_list = []
    chart_loc = "<p class='alert alert-info'>Sem dados para os filtros selecionados.</p>"
    chart_atr = "<p class='alert alert-info'>Sem dados para os filtros selecionados.</p>"
    sel = [r for r in (selected_regioes or []) if r]
    if not df_filtered.empty and col_regiao is not None and col_regiao in df_filtered.columns:
        mask_ap = (df_filtered["Is_Aprovada"] == True) if "Is_Aprovada" in df_filtered.columns else pd.Series(True, index=df_filtered.index)
        df_rb = df_filtered.assign(
            Aprov_Atrasada=mask_ap & (df_filtered["Status_Prazo"] == "Atrasada"),
            Aprov_Urgencia=mask_ap & (df_filtered["Status_Prazo"] == "Urgência"),
        )
        df_ra = df_rb.groupby(col_regiao).agg(
            Total=("Status_Prazo", "count"),
            Atrasadas=("Aprov_Atrasada", "sum"),
            Urgencia=("Aprov_Urgencia", "sum"),
            Alertas=("Status_Prazo", lambda x: (x == "Alerta de Prazo").sum()),
        ).reset_index()
        for col in ("Total", "Atrasadas", "Urgencia", "Alertas"):
            df_ra[col] = pd.to_numeric(df_ra[col], errors="coerce").fillna(0).astype(int)
        df_ra["Total Critico"] = df_ra["Atrasadas"] + df_ra["Urgencia"] + df_ra["Alertas"]
        df_ra = df_ra.sort_values("Total", ascending=False)
        regioes_list = df_ra[col_regiao].tolist()
        df_sel = df_ra[df_ra[col_regiao].isin(sel)] if sel else df_ra
        if not df_sel.empty:
            chart_loc = charts.chart_regiao_quantidade(df_sel, col_regiao)
            chart_atr = charts.chart_regiao_atrasos(df_sel, col_regiao)
        rows = [
            {
                "regiao": r[col_regiao],
                "total": int(r["Total"]),
                "atrasadas": int(r["Atrasadas"]),
                "urgencia": int(r["Urgencia"]),
                "alertas": int(r["Alertas"]),
                "critico": int(r["Total Critico"]),
            }
            for _, r in df_sel.iterrows()
        ]
    return {
        "regioes_list": regioes_list,
        "selected_regioes": sel,
        "chart_loc": chart_loc,
        "chart_atr": chart_atr,
        "rows": rows,
    }


def _get_detalhes_filter_options(bundle: data_engine.DatasetBundle, user: dict) -> tuple[list[str], list[str], dict[str, list[str]]]:
    regioes: list[str] = []
    tecnicos: list[str] = []
    tec_regioes_map: dict[str, list[str]] = {}
    show_tec_filter = user.get("nivel") in ("SubGerencial", "Gerencial", "ADM")
    df_opts = bundle.df if bundle.df is not None else pd.DataFrame()
    if not df_opts.empty and user.get("nivel") == "Usuario" and user.get("nome") and user["nome"] in df_opts["Responsavel"].unique():
        df_opts = df_opts[df_opts["Responsavel"] == user["nome"]]
    col_reg_opt = bundle.col_regiao
    if not df_opts.empty and col_reg_opt is not None and col_reg_opt in df_opts.columns:
        regioes = sorted({str(x).strip() for x in df_opts[col_reg_opt].dropna().unique() if str(x).strip()})
    if show_tec_filter and not df_opts.empty and "Responsavel" in df_opts.columns:
        tecnicos = sorted({str(x).strip() for x in df_opts["Responsavel"].dropna().unique() if str(x).strip()})
        df_map_esc = db_manager.get_mapeamento_regioes()
        sigla_to_full: dict[str, list[str]] = {}
        for r_full in regioes:
            sig = r_full[:2].upper()
            sigla_to_full.setdefault(sig, []).append(r_full)
        for t in tecnicos:
            regs_set = set()
            if col_reg_opt is not None and col_reg_opt in df_opts.columns:
                regs_set.update(
                    str(x).strip() for x in df_opts[df_opts["Responsavel"] == t][col_reg_opt].dropna().unique() if str(x).strip()
                )
            if df_map_esc is not None and not df_map_esc.empty:
                for sig in df_map_esc[df_map_esc["responsavel"] == t]["sigla_regiao"].dropna().unique():
                    regs_set.update(sigla_to_full.get(str(sig).strip().upper(), []))
            tec_regioes_map[t] = sorted(regs_set)
    return regioes, tecnicos, tec_regioes_map


# --- Abas Principais ---
@app.get("/tabs/{tab_name}", response_class=HTMLResponse)
async def load_tab(request: Request, tab_name: str, offset: int = Query(default=0)):
    user, err = _require_user_htmx(request)
    if err is not None or user is None:
        return err or HTMLResponse(status_code=401)

    allowed = dict(_allowed_tabs(user["nivel"]))
    if tab_name not in allowed:
        return HTMLResponse('<div class="alert alert-err">Acesso não autorizado ou aba inexistente.</div>', status_code=403)

    if tab_name == "calendario":
        hoje = date.today()
        m1_month = (hoje.month - 1 + offset) % 12 + 1
        m1_year = hoje.year + (hoje.month - 1 + offset) // 12
        m2_month = m1_month % 12 + 1
        m2_year = m1_year + (1 if m1_month == 12 else 0)
        title_m1, html_days_m1 = render_month_calendar_html(m1_year, m1_month, hoje)
        title_m2, html_days_m2 = render_month_calendar_html(m2_year, m2_month, hoje)
        html_tab = templates.get_template("partials/calendario.html").render(
            offset=offset,
            title_m1=title_m1,
            html_days_m1=html_days_m1,
            title_m2=title_m2,
            html_days_m2=html_days_m2,
        )
        bundle = data_engine.get_dataset()
        return HTMLResponse(html_tab + _render_kpis_oob(bundle, user))

    bundle = data_engine.get_dataset()
    ov = _get_email_overrides(user["matricula"])
    kpi_res = data_engine.compute_filtered_and_kpis(bundle, user, email_overrides=ov)
    df_filtered = kpi_res["df_filtered"]

    if tab_name == "malha":
        ctx = _build_malha_ctx(df_filtered, bundle.col_malha)
        ctx["periodo_atual"] = "11D"
        html_tab = templates.get_template("partials/malha.html").render(**ctx)
        return HTMLResponse(html_tab + _render_kpis_oob(bundle, user))

    if tab_name == "regiao":
        ctx = _build_regiao_ctx(df_filtered, bundle.col_regiao, selected_regioes=[])
        ctx["periodo_atual"] = "11D"
        regioes_all, tecnicos, tec_regioes_map = _get_detalhes_filter_options(bundle, user)
        ctx["regioes_all"] = regioes_all
        ctx["tecnicos"] = tecnicos
        ctx["tec_regioes_map"] = tec_regioes_map
        ctx["show_tec_filter"] = user.get("nivel") in ("SubGerencial", "Gerencial", "ADM")
        html_tab = templates.get_template("partials/regiao.html").render(**ctx)
        return HTMLResponse(html_tab + _render_kpis_oob(bundle, user))

    if tab_name == "detalhes":
        regioes, tecnicos, tec_regioes_map = _get_detalhes_filter_options(bundle, user)
        show_tec_filter = user.get("nivel") in ("SubGerencial", "Gerencial", "ADM")
        return templates.TemplateResponse(
            request,
            "partials/detalhes.html",
            {
                "regioes": regioes,
                "tecnicos": tecnicos,
                "tec_regioes_map": tec_regioes_map,
                "show_tec_filter": show_tec_filter,
                "periodo_atual": "11D",
            },
        )

    if tab_name == "relatorios":
        usuarios_d1, regioes_rel = _get_relatorios_options()
        return templates.TemplateResponse(
            request,
            "partials/relatorios.html",
            {"usuarios_d1": usuarios_d1, "regioes_rel": regioes_rel},
        )

    if tab_name == "config":
        html_tab = templates.get_template("partials/config.html").render(user=user)
        return HTMLResponse(html_tab + _render_kpis_oob(bundle, user))

    return HTMLResponse("<p>Aba não implementada.</p>", status_code=404)


# --- Malha & Região (Filtros dinâmicos) ---
@app.get("/partials/malha/dados", response_class=HTMLResponse)
async def malha_dados(request: Request, periodo: str = Query(default="11D")):
    user, err = _require_user_htmx(request)
    if err is not None or user is None:
        return err or HTMLResponse(status_code=401)
    bundle = data_engine.get_dataset()
    s_dt, e_dt = bundle.presets.get(periodo, bundle.presets["11D"])
    kpi_res = data_engine.compute_filtered_and_kpis(
        bundle, user, start_date=s_dt, end_date=e_dt, email_overrides=_get_email_overrides(user["matricula"])
    )
    ctx = _build_malha_ctx(kpi_res["df_filtered"], bundle.col_malha)
    html_m = templates.get_template("partials/malha_dados.html").render(**ctx)
    return HTMLResponse(html_m + _render_kpis_oob(bundle, user, start_date=s_dt, end_date=e_dt))


@app.get("/partials/regiao/grafico", response_class=HTMLResponse)
async def regiao_grafico(
    request: Request,
    periodo: str = Query(default="11D"),
    tecnicos: list[str] = Query(default=[]),
    regioes: list[str] = Query(default=[]),
):
    user, err = _require_user_htmx(request)
    if err is not None or user is None:
        return err or HTMLResponse(status_code=401)
    bundle = data_engine.get_dataset()
    s_dt, e_dt = bundle.presets.get(periodo, bundle.presets["11D"])
    kpi_res = data_engine.compute_filtered_and_kpis(
        bundle,
        user,
        start_date=s_dt,
        end_date=e_dt,
        regiao=regioes or None,
        responsavel=tecnicos or None,
        email_overrides=_get_email_overrides(user["matricula"]),
    )
    ctx = _build_regiao_ctx(kpi_res["df_filtered"], bundle.col_regiao, selected_regioes=regioes)
    html_r = templates.get_template("partials/regiao_grafico.html").render(**ctx)
    return HTMLResponse(html_r + _render_kpis_oob(bundle, user, start_date=s_dt, end_date=e_dt, regioes=regioes, resp=tecnicos))


# --- Dados Detalhados ---
@app.get("/partials/detalhes/tabela", response_class=HTMLResponse)
async def detalhes_tabela(
    request: Request,
    sit: list[str] = Query(default=[]),
    prazo: list[str] = Query(default=[]),
    tecnicos: list[str] = Query(default=[]),
    regioes: list[str] = Query(default=[]),
    periodo: str = Query(default="11D"),
    q: str = Query(default=""),
):
    user, err = _require_user_htmx(request)
    if err is not None or user is None:
        return err or HTMLResponse(status_code=401)
    bundle = data_engine.get_dataset()
    s_dt, e_dt = bundle.presets.get(periodo, bundle.presets["11D"])
    ov = _get_email_overrides(user["matricula"])
    kpi_res = data_engine.compute_filtered_and_kpis(
        bundle,
        user,
        start_date=s_dt,
        end_date=e_dt,
        regiao=regioes or None,
        responsavel=tecnicos or None,
        email_overrides=ov,
    )
    df_view = kpi_res["df_filtered"]

    if not df_view.empty:
        if sit:
            mask_sit = pd.Series(False, index=df_view.index)
            if "Aprovada" in sit and "Is_Aprovada" in df_view.columns:
                mask_sit = mask_sit | df_view["Is_Aprovada"]
            if "Em Elaboração" in sit and "Is_Elaboracao" in df_view.columns:
                mask_sit = mask_sit | df_view["Is_Elaboracao"]
            df_view = df_view[mask_sit]
        else:
            df_view = df_view.iloc[0:0]

        if prazo and not df_view.empty:
            df_view = df_view[df_view["Status_Prazo"].isin(prazo)]
        elif not prazo:
            df_view = df_view.iloc[0:0]

        termo = q.strip()
        if termo and not df_view.empty:
            mask_q = df_view.astype(str).apply(lambda col: col.str.contains(termo, case=False, na=False, regex=False)).any(axis=1)
            df_view = df_view[mask_q]

    table = data_engine.build_styled_table(df_view, bundle.col_situacao, email_overrides=ov, limit=500)
    html_tbl = templates.get_template("partials/detalhes_dados.html").render(table=table)
    return HTMLResponse(html_tbl + _render_kpis_oob(bundle, user, start_date=s_dt, end_date=e_dt, regioes=regioes, resp=tecnicos))


@app.post("/partials/detalhes/sync-emails", response_class=HTMLResponse)
async def detalhes_sync_emails(request: Request):
    user, err = _require_user_htmx(request)
    if err is not None or user is None:
        return err or HTMLResponse(status_code=401)
    bundle = data_engine.get_dataset()
    df_base = bundle.df if bundle.df is not None else pd.DataFrame()
    col_sol = bundle.col_sol
    col_urg = bundle.col_urgencia

    def _is_urg(val):
        if pd.isna(val):
            return False
        s = str(val).strip().upper()
        if s in ("SEM", "NÃO", "NAO", "N", "FALSE", "0", ""):
            return False
        return s in ("SIM", "S", "TRUE", "1") or "SIM" in s or s.startswith("S")

    solics_urg = []
    if not df_base.empty and col_sol and col_urg and col_urg in df_base.columns:
        solics_urg = df_base[df_base[col_urg].apply(_is_urg)][col_sol].dropna().unique().tolist()

    path_script = str(BASE_DIR.parent / "scripts" / "sync_emails.ps1")
    mensagens = []
    ov = _EMAIL_OVERRIDES.setdefault(user["matricula"], {"map_email_decp": {}, "map_email_urgencia": {}})

    try:
        res_decp = subprocess.run(
            ["powershell.exe", "-ExecutionPolicy", "Bypass", "-File", path_script, "ALL", "SHM-gestaodecp@cemig.com.br"],
            capture_output=True, text=True, encoding="utf-8", timeout=60,
        )
        if res_decp.returncode == 0 and res_decp.stdout.strip():
            map_decp = json.loads(res_decp.stdout)
            ov["map_email_decp"].update(map_decp)
            try:
                db_manager.atualizar_email_decp_bd(map_decp)
            except Exception:
                pass
            mensagens.append(f"DECP: {sum(1 for v in map_decp.values() if v)} e-mails na caixa")
    except Exception:
        pass

    if solics_urg:
        try:
            ids_str = ",".join(str(s) for s in solics_urg)
            res_urg = subprocess.run(
                ["powershell.exe", "-ExecutionPolicy", "Bypass", "-File", path_script, ids_str, "SHM-man-urgencia@cemig.com.br"],
                capture_output=True, text=True, encoding="utf-8", timeout=60,
            )
            if res_urg.returncode == 0 and res_urg.stdout.strip():
                map_urg = json.loads(res_urg.stdout)
                ov["map_email_urgencia"].update(map_urg)
                try:
                    db_manager.atualizar_email_urgencia_bd(map_urg)
                except Exception:
                    pass
                mensagens.append(f"Urgência: {sum(1 for v in map_urg.values() if v)}/{len(map_urg)}")
        except Exception:
            pass

    data_engine.invalidate_cache()
    if mensagens:
        banner = f'<div class="alert alert-ok">✅ Sincronização concluída! ({" | ".join(mensagens)})</div>'
    else:
        banner = '<div class="alert alert-warn">Falha ao comunicar com o Outlook. Verifique se o aplicativo está aberto com acesso às caixas compartilhadas.</div>'
    trigger = '<script>htmx.trigger("#detalhes-filter-form", "change");</script>'
    return HTMLResponse(banner + trigger)


# --- Relatórios & Gestão ---
def _get_relatorios_options() -> tuple[list[str], list[str]]:
    usuarios_d1 = []
    regioes_rel = []
    conn = None
    try:
        conn = db_manager.get_connection_config(read_only=True)
        q = """
            SELECT DISTINCT COALESCE(u.nome, u_fb.nome, 'Não Atribuído') as nome_responsavel
            FROM eventos_diarios e
            LEFT JOIN usuarios u ON lower(e.matricula_responsavel) = lower(u.matricula)
            LEFT JOIN usuarios u_fb ON (
                length(e.matricula_responsavel) = 6
                AND lower(substr(e.matricula_responsavel, 1, 1)) = lower(substr(u_fb.matricula, 1, 1))
                AND '0' || substr(e.matricula_responsavel, 2) = substr(u_fb.matricula, 2)
            )
        """
        df_u = pd.read_sql(q, conn)
        if not df_u.empty:
            usuarios_d1 = sorted([str(x) for x in df_u["nome_responsavel"].dropna().unique().tolist() if x != "Não Atribuído"])
    except Exception:
        pass
    finally:
        if conn:
            try:
                conn.close()
            except Exception:
                pass
    try:
        regioes_rel = db_manager.get_lista_regioes_eventos() or []
    except Exception:
        pass
    return usuarios_d1, regioes_rel


def _build_equipe_ctx(bundle: data_engine.DatasetBundle, resp: str, regioes: list[str], dt_ini: str | None, dt_fim: str | None) -> dict:
    hoje = date.today()
    limite_inf = date(2026, 7, 7)
    presets = {
        "8D": (hoje.isoformat(), bundle.presets["8D"][1].isoformat()),
        "9D": (hoje.isoformat(), bundle.presets["9D"][1].isoformat()),
        "10D": (hoje.isoformat(), bundle.presets["10D"][1].isoformat()),
        "11D": (hoje.isoformat(), bundle.presets["11D"][1].isoformat()),
        "30D": (hoje.isoformat(), bundle.presets["30D"][1].isoformat()),
        "60D": (hoje.isoformat(), bundle.presets["60D"][1].isoformat()),
        "TODOS": (limite_inf.isoformat(), max(bundle.max_date, bundle.default_max).isoformat()),
    }
    eq_ini_s = dt_ini or hoje.isoformat()
    eq_fim_s = dt_fim or bundle.presets["11D"][1].isoformat()
    active_p = next((k for k, v in presets.items() if v == (eq_ini_s, eq_fim_s)), "")

    df_eq = bundle.df.copy() if bundle.df is not None else pd.DataFrame()
    if not df_eq.empty:
        try:
            d_i = date.fromisoformat(eq_ini_s)
            d_f = date.fromisoformat(eq_fim_s)
            if bundle.col_filtro_data in df_eq.columns:
                s_dt = pd.to_datetime(df_eq[bundle.col_filtro_data], errors="coerce").dt.date
                mask_bk = df_eq.get("Is_Aprovada", pd.Series(False, index=df_eq.index)) | df_eq.get("Is_Elaboracao", pd.Series(False, index=df_eq.index))
                df_eq = df_eq[(s_dt <= d_f) & ((s_dt >= d_i) | mask_bk)]
        except Exception:
            pass
        if resp and resp != "Todos (Visão Global)":
            df_eq = df_eq[df_eq["Responsavel"] == resp]
        regs_clean = [r.strip().upper() for r in regioes if r and r not in ("Todas", "Todas (Visão Global)")]
        if regs_clean and bundle.col_regiao is not None and bundle.col_regiao in df_eq.columns:
            col_s = df_eq[bundle.col_regiao].astype(str).str.strip().str.upper()
            mask_r = pd.Series(False, index=df_eq.index)
            for ru in regs_clean:
                mask_r = mask_r | (col_s == ru) | col_s.str.startswith(ru)
            df_eq = df_eq[mask_r]

    equipe_rows = []
    chart_vol = "<p class='alert alert-info'>Sem dados.</p>"
    chart_atr = "<p class='alert alert-info'>Sem dados.</p>"
    if not df_eq.empty:
        df_eq["Responsavel"] = df_eq["Responsavel"].apply(data_engine.encurtar_nome_responsavel)
        mask_ap = (df_eq["Is_Aprovada"] == True) if "Is_Aprovada" in df_eq.columns else pd.Series(True, index=df_eq.index)
        df_eq["Aprovada_Atrasada"] = mask_ap & (df_eq["Status_Prazo"] == "Atrasada")
        df_eq["Aprovada_Urgencia"] = mask_ap & (df_eq["Status_Prazo"] == "Urgência")
        df_agg = df_eq.groupby("Responsavel").agg(
            Total=("Status_Prazo", "count"),
            Em_Elaboracao=("Is_Elaboracao", "sum"),
            Atrasadas=("Aprovada_Atrasada", "sum"),
            Urgencia=("Aprovada_Urgencia", "sum"),
            Alertas=("Status_Prazo", lambda x: (x == "Alerta de Prazo").sum()),
        ).reset_index()
        for c in ("Total", "Em_Elaboracao", "Atrasadas", "Urgencia", "Alertas"):
            df_agg[c] = pd.to_numeric(df_agg[c], errors="coerce").fillna(0).astype(int)
        df_agg["Total Critico"] = df_agg["Atrasadas"] + df_agg["Urgencia"] + df_agg["Alertas"]
        df_agg = df_agg.sort_values("Total", ascending=False)
        chart_vol = charts.chart_volume_responsavel(df_agg)
        chart_atr = charts.chart_atrasos_responsavel(df_agg)
        equipe_rows = [
            {
                "responsavel": r["Responsavel"],
                "total": int(r["Total"]),
                "em_elaboracao": int(r["Em_Elaboracao"]),
                "alertas": int(r["Alertas"]),
                "atrasadas": int(r["Atrasadas"]),
                "urgencia": int(r["Urgencia"]),
                "critico": int(r["Total Critico"]),
            }
            for _, r in df_agg.iterrows()
        ]
    return {
        "eq_ini": eq_ini_s,
        "eq_fim": eq_fim_s,
        "eq_presets": presets,
        "eq_preset_active": active_p,
        "chart_vol_resp": chart_vol,
        "chart_atr_resp": chart_atr,
        "equipe_rows": equipe_rows,
    }


def _build_tecnico_ctx(resp: str, regioes: list[str], dt_ini: str | None, dt_fim: str | None) -> dict:
    hoje = date.today()
    limite_inf = date(2026, 7, 7)
    ini_default = max(limite_inf, hoje - timedelta(days=15))
    perf_ini = dt_ini or ini_default.isoformat()
    perf_fim = dt_fim or hoje.isoformat()

    resp_d1 = None if (not resp or resp == "Todos (Visão Global)") else resp
    chart_perf = ""
    resumo_prod = None
    chart_prod_ret = ""
    retidas_cols = []
    retidas_rows = []
    aprovadas_paradas_rows = []
    aprovadas_paradas_cols = [
        "Solicitação", "Região", "Data Aprovação", "Data de Início",
        "Dias Corridos Parada", "Dias Úteis Parada", "Finalidade",
    ]

    if resp_d1:
        aprovadas_paradas_rows = data_engine.get_aprovadas_paradas_tecnico(resp_d1, min_dias=2)
        df_perf = db_manager.get_performance_d1(resp_d1, data_inicio=perf_ini, data_fim=perf_fim)
        chart_perf = charts.chart_performance_tecnico(df_perf, resp_d1)
        try:
            resumo_prod = db_manager.get_resumo_produtividade_retencao_tecnico(
                resp_d1, data_inicio=perf_ini, data_fim=perf_fim, df_perf=df_perf
            )
            if resumo_prod and (resumo_prod.get("tem_dados_marco_zero") or resumo_prod.get("qtd_atual_retidas_total", 0) > 0):
                chart_prod_ret = charts.chart_produtividade_media(resumo_prod)
                df_ret = resumo_prod.get("detalhes_retencao")
                if df_ret is not None and not df_ret.empty:
                    retidas_cols = list(df_ret.columns)
                    retidas_rows = df_ret.fillna("—").to_dict(orient="records")
            else:
                resumo_prod = None
        except Exception:
            resumo_prod = None

    regs_clean = [r for r in regioes if r and r not in ("Todas", "Todas (Visão Global)")]
    if not regs_clean:
        regiao_label = "Todas (Visão Global)"
        df_fluxo = db_manager.get_fluxo_diario_novas_tratadas(
            data_inicio=perf_ini, data_fim=perf_fim, regiao=regiao_label, responsavel=resp
        )
    elif len(regs_clean) == 1:
        regiao_label = regs_clean[0]
        df_fluxo = db_manager.get_fluxo_diario_novas_tratadas(
            data_inicio=perf_ini, data_fim=perf_fim, regiao=regiao_label, responsavel=resp
        )
    else:
        regiao_label = ", ".join(regs_clean)
        partes_flx = [
            db_manager.get_fluxo_diario_novas_tratadas(
                data_inicio=perf_ini, data_fim=perf_fim, regiao=rg, responsavel=resp
            )
            for rg in regs_clean
        ]
        partes_flx = [p for p in partes_flx if p is not None and not p.empty]
        if partes_flx:
            df_fluxo = pd.concat(partes_flx, ignore_index=True).groupby("Data", as_index=False)[["Novas", "Tratadas", "Reprovadas"]].sum().sort_values("Data")
        else:
            df_fluxo = pd.DataFrame(columns=["Data", "Novas", "Tratadas", "Reprovadas"])

    tot_novas = int(df_fluxo["Novas"].sum()) if df_fluxo is not None and not df_fluxo.empty else 0
    tot_tratadas = int(df_fluxo["Tratadas"].sum()) if df_fluxo is not None and not df_fluxo.empty else 0
    tot_reprovadas = int(df_fluxo["Reprovadas"].sum()) if (df_fluxo is not None and not df_fluxo.empty and "Reprovadas" in df_fluxo.columns) else 0
    saldo = tot_novas - (tot_tratadas + tot_reprovadas)
    chart_fluxo = charts.chart_fluxo_manobras(df_fluxo, regiao_label, resp)

    df_rank = db_manager.get_rank_saldo_regioes(data_inicio=perf_ini, data_fim=perf_fim, responsavel=resp)
    try:
        dt_i_br = date.fromisoformat(perf_ini).strftime("%d/%m/%Y")
        dt_f_br = date.fromisoformat(perf_fim).strftime("%d/%m/%Y")
    except Exception:
        dt_i_br, dt_f_br = perf_ini, perf_fim

    if df_rank is not None and not df_rank.empty:
        df_p = df_rank[df_rank["Saldo"] > 0].sort_values(by=["Saldo", "Novas"], ascending=[False, False])
        df_m = df_rank[df_rank["Saldo"] <= 0].sort_values(by=["Saldo", "Novas"], ascending=[True, True])
        chart_rank_p = charts.chart_rank_elevadas(df_p, dt_i_br, dt_f_br)
        chart_rank_m = charts.chart_rank_controladas(df_m, dt_i_br, dt_f_br)
    else:
        chart_rank_p = "<p class='alert alert-info'>Nenhum dado de saldo por região.</p>"
        chart_rank_m = "<p class='alert alert-info'>Nenhum dado de saldo por região.</p>"

    return {
        "hoje_iso": hoje.isoformat(),
        "perf_ini": perf_ini,
        "perf_fim": perf_fim,
        "resp_d1": resp_d1,
        "chart_perf": chart_perf,
        "resumo_prod": resumo_prod,
        "chart_prod_ret": chart_prod_ret,
        "retidas_cols": retidas_cols,
        "retidas_rows": retidas_rows,
        "aprovadas_paradas_cols": aprovadas_paradas_cols,
        "aprovadas_paradas_rows": aprovadas_paradas_rows,
        "tot_novas_fmt": f"{tot_novas:,}".replace(",", "."),
        "tot_tratadas_fmt": f"{tot_tratadas:,}".replace(",", "."),
        "tot_reprovadas_fmt": f"{tot_reprovadas:,}".replace(",", "."),
        "saldo": saldo,
        "saldo_fmt": (f"+{saldo:,}" if saldo > 0 else f"{saldo:,}").replace(",", "."),
        "icon_people": data_engine.ICONS["people"],
        "icon_tick": data_engine.ICONS["tick"],
        "icon_danger": data_engine.ICONS["danger"],
        "icon_flash": data_engine.ICONS["flash"],
        "chart_fluxo": chart_fluxo,
        "chart_rank_p": chart_rank_p,
        "chart_rank_m": chart_rank_m,
    }


def _build_handover_ctx(user: dict, regiao: str = "Todas (Visão Global)", resp: str = "Todos", msg_ok: str | None = None) -> dict:
    df_trans = db_manager.get_historico_transicoes()
    regioes_trans = []
    responsaveis_trans = []
    rows = []
    ultima = None
    if df_trans is not None and not df_trans.empty:
        regioes_trans = sorted(df_trans["sigla_regiao"].dropna().unique().tolist())
        todos_r = pd.concat([df_trans["nome_anterior"], df_trans["nome_novo"]]).dropna().unique().tolist()
        responsaveis_trans = sorted([u for u in todos_r if u != "Não Atribuído"])

        df_f = df_trans.copy()
        if regiao and regiao != "Todas (Visão Global)":
            df_f = df_f[df_f["sigla_regiao"] == regiao]
        if resp and resp != "Todos":
            df_f = df_f[(df_f["nome_anterior"] == resp) | (df_f["nome_novo"] == resp)]

        if not df_f.empty:
            df_f["data_dt"] = pd.to_datetime(df_f["data_transicao"], errors="coerce")
            df_f = df_f.sort_values(by=["data_dt", "id"], ascending=[False, False])
            for c in ("aprovadas_herdadas", "atrasadas_herdadas", "du8_herdadas", "du9_herdadas", "du10_herdadas", "du11_herdadas", "total_pendentes"):
                if c not in df_f.columns:
                    df_f[c] = 0
                df_f[c] = pd.to_numeric(df_f[c], errors="coerce").fillna(0).astype(int)
            for _, r in df_f.iterrows():
                dt_fmt = r["data_dt"].strftime("%d/%m/%Y %H:%M") if pd.notna(r["data_dt"]) else str(r["data_transicao"])
                rows.append({
                    "id": int(r["id"]),
                    "data_fmt": dt_fmt,
                    "sigla_regiao": r["sigla_regiao"],
                    "nome_anterior": r["nome_anterior"],
                    "nome_novo": r["nome_novo"],
                    "aprovadas_herdadas": int(r["aprovadas_herdadas"]),
                    "atrasadas_herdadas": int(r["atrasadas_herdadas"]),
                    "du8_herdadas": int(r["du8_herdadas"]),
                    "du9_herdadas": int(r["du9_herdadas"]),
                    "du10_herdadas": int(r["du10_herdadas"]),
                    "du11_herdadas": int(r["du11_herdadas"]),
                    "total_pendentes": int(r["total_pendentes"]),
                })
            ultima = rows[0] if rows else None

    return {
        "user": user,
        "regioes_trans": regioes_trans,
        "responsaveis_trans": responsaveis_trans,
        "reg_sel": regiao,
        "resp_sel": resp,
        "rows": rows,
        "ultima": ultima,
        "msg_ok": msg_ok,
    }


@app.get("/partials/relatorios/all", response_class=HTMLResponse)
async def relatorios_all(
    request: Request,
    resp: str = Query(default="Todos (Visão Global)"),
    regioes: list[str] = Query(default=[]),
    dt_ini: str = Query(default=""),
    dt_fim: str = Query(default=""),
):
    user, err = _require_user_htmx(request)
    if err is not None or user is None:
        return err or HTMLResponse(status_code=401)
    bundle = data_engine.get_dataset()
    ctx = {}
    eq_ctx = _build_equipe_ctx(bundle, resp, regioes, dt_ini or None, dt_fim or None)
    ctx.update(eq_ctx)
    ctx.update(_build_tecnico_ctx(resp, regioes, None, None))
    ctx.update(_build_handover_ctx(user))
    html_all = templates.get_template("partials/relatorios_all.html").render(**ctx)
    s_dt = date.fromisoformat(eq_ctx["eq_ini"])
    e_dt = date.fromisoformat(eq_ctx["eq_fim"])
    return HTMLResponse(html_all + _render_kpis_oob(bundle, user, start_date=s_dt, end_date=e_dt, regioes=regioes, resp=resp))


@app.get("/partials/relatorios/equipe", response_class=HTMLResponse)
async def relatorios_equipe(
    request: Request,
    resp: str = Query(default="Todos (Visão Global)"),
    regioes: list[str] = Query(default=[]),
    dt_ini: str = Query(default=""),
    dt_fim: str = Query(default=""),
):
    user, err = _require_user_htmx(request)
    if err is not None or user is None:
        return err or HTMLResponse(status_code=401)
    bundle = data_engine.get_dataset()
    ctx = _build_equipe_ctx(bundle, resp, regioes, dt_ini or None, dt_fim or None)
    html_eq = templates.get_template("partials/relatorios_equipe.html").render(**ctx)
    s_dt = date.fromisoformat(ctx["eq_ini"])
    e_dt = date.fromisoformat(ctx["eq_fim"])
    return HTMLResponse(html_eq + _render_kpis_oob(bundle, user, start_date=s_dt, end_date=e_dt, regioes=regioes, resp=resp))


@app.get("/partials/relatorios/tecnico", response_class=HTMLResponse)
async def relatorios_tecnico(
    request: Request,
    resp: str = Query(default="Todos (Visão Global)"),
    regioes: list[str] = Query(default=[]),
    dt_ini: str = Query(default=""),
    dt_fim: str = Query(default=""),
):
    user, err = _require_user_htmx(request)
    if err is not None or user is None:
        return err or HTMLResponse(status_code=401)
    ctx = _build_tecnico_ctx(resp, regioes, dt_ini or None, dt_fim or None)
    return templates.TemplateResponse(request, "partials/relatorios_tecnico.html", ctx)


@app.get("/partials/relatorios/drilldown", response_class=HTMLResponse)
async def relatorios_drilldown(
    request: Request,
    resp: str = Query(...),
    data: str = Query(...),
    serie: str = Query(...),
):
    user, err = _require_user_htmx(request)
    if err is not None or user is None:
        return err or HTMLResponse(status_code=401)
    df_drill = db_manager.get_detalhe_drilldown_performance(resp, data, serie)
    resumo_regiao = []
    resumo_situacao = []
    cols = []
    rows = []
    if df_drill is not None and not df_drill.empty:
        if "Região" in df_drill.columns:
            vc = df_drill["Região"].value_counts()
            resumo_regiao = [{"regiao": k, "qtd": int(v)} for k, v in vc.items()]
        is_aprov = "aprovada" in serie.lower() or "nova" in serie.lower()
        if not is_aprov and "Situação" in df_drill.columns:
            vcs = df_drill["Situação"].value_counts()
            resumo_situacao = [{"situacao": k, "qtd": int(v)} for k, v in vcs.items()]
        cols = list(df_drill.columns)
        rows = df_drill.fillna("—").to_dict(orient="records")
    return templates.TemplateResponse(
        request,
        "partials/relatorios_drilldown.html",
        {
            "nome_serie": serie,
            "data_clicada": data,
            "resp_d1": resp,
            "resumo_regiao": resumo_regiao,
            "resumo_situacao": resumo_situacao,
            "cols": cols,
            "rows": rows,
        },
    )


@app.get("/partials/relatorios/handover", response_class=HTMLResponse)
async def relatorios_handover(
    request: Request,
    regiao: str = Query(default="Todas (Visão Global)"),
    resp: str = Query(default="Todos"),
):
    user, err = _require_user_htmx(request)
    if err is not None or user is None:
        return err or HTMLResponse(status_code=401)
    return templates.TemplateResponse(request, "partials/relatorios_handover.html", _build_handover_ctx(user, regiao, resp))


@app.post("/partials/relatorios/handover/delete", response_class=HTMLResponse)
async def relatorios_handover_delete(
    request: Request,
    id_transicao: int = Form(...),
    regiao: str = Form(default="Todas (Visão Global)"),
    resp: str = Form(default="Todos"),
):
    user, err = _require_user_htmx(request)
    if err is not None or user is None:
        return err or HTMLResponse(status_code=401)
    if user.get("nivel") != "ADM":
        return HTMLResponse('<div class="alert alert-err">Apenas ADM pode excluir registros de transição.</div>', status_code=403)
    ok = db_manager.deletar_transicao_regiao(id_transicao)
    msg = "Registro de transição excluído com sucesso!" if ok else None
    return templates.TemplateResponse(request, "partials/relatorios_handover.html", _build_handover_ctx(user, regiao, resp, msg_ok=msg))


# --- Configurações: Usuários & Escala ---
def _render_usuarios_ctx(current_matricula: str, q: str = "", active_subtab: str = "lista", msg_ok: str | None = None, msg_err: str | None = None) -> dict:
    df_u = db_manager.listar_usuarios()
    usuarios = []
    if df_u is not None and not df_u.empty:
        termo = q.strip().lower()
        if termo:
            mask = df_u["nome"].astype(str).str.lower().str.contains(termo, na=False) | df_u["matricula"].astype(str).str.lower().str.contains(termo, na=False)
            df_u = df_u[mask]
        for _, r in df_u.iterrows():
            email_val = str(r.get("email", "") or "").strip()
            if email_val.upper() == "DESLIGADO":
                email_val = ""
            usuarios.append({
                "matricula": str(r["matricula"]).strip(),
                "nome": str(r["nome"]).strip(),
                "nivel": str(r["nivel"]).strip(),
                "email": email_val,
                "badge_cls": _badge_class(str(r["nivel"]).strip()),
            })
    return {
        "usuarios": usuarios,
        "current_matricula": current_matricula,
        "q": q,
        "active_subtab": active_subtab,
        "msg_ok": msg_ok,
        "msg_err": msg_err,
    }


@app.get("/partials/config/usuarios", response_class=HTMLResponse)
async def config_usuarios_list(request: Request, q: str = Query(default="")):
    user, err = _require_user_htmx(request)
    if err is not None or user is None:
        return err or HTMLResponse(status_code=401)
    if user.get("nivel") != "ADM":
        return HTMLResponse('<div class="alert alert-err">Acesso restrito ao ADM.</div>', status_code=403)
    return templates.TemplateResponse(request, "partials/config_usuarios.html", _render_usuarios_ctx(user["matricula"], q=q))


@app.post("/partials/config/usuarios/create", response_class=HTMLResponse)
async def config_usuarios_create(
    request: Request,
    matricula: str = Form(...),
    nome: str = Form(...),
    nivel: str = Form(...),
    email: str = Form(default=""),
):
    user, err = _require_user_htmx(request)
    if err is not None or user is None:
        return err or HTMLResponse(status_code=401)
    if user.get("nivel") != "ADM":
        return HTMLResponse('<div class="alert alert-err">Acesso restrito.</div>', status_code=403)
    ok = db_manager.criar_usuario(matricula.strip(), nome.strip(), nivel.strip(), email.strip())
    if ok:
        ctx = _render_usuarios_ctx(user["matricula"], msg_ok="Usuário criado com sucesso! Senha inicial: 12345")
    else:
        ctx = _render_usuarios_ctx(user["matricula"], active_subtab="novo", msg_err="Erro ao criar usuário. Verifique se a matrícula já existe.")
    return templates.TemplateResponse(request, "partials/config_usuarios.html", ctx)


@app.get("/partials/config/usuarios/{matricula}/edit", response_class=HTMLResponse)
async def config_usuario_edit_modal(request: Request, matricula: str):
    user, err = _require_user_htmx(request)
    if err is not None or user is None:
        return err or HTMLResponse(status_code=401)
    if user.get("nivel") != "ADM":
        return HTMLResponse('<div class="alert alert-err">Acesso restrito.</div>', status_code=403)
    df_u = db_manager.listar_usuarios()
    row = df_u[df_u["matricula"].astype(str).str.strip().str.lower() == matricula.strip().lower()]
    if row.empty:
        return HTMLResponse('<div class="alert alert-err">Usuário não encontrado.</div>', status_code=404)
    r = row.iloc[0]
    return templates.TemplateResponse(
        request,
        "partials/config_usuario_modal.html",
        {
            "matricula": str(r["matricula"]).strip(),
            "nome": str(r["nome"]).strip(),
            "nivel": str(r["nivel"]).strip(),
            "email": str(r.get("email", "") or "").strip(),
        },
    )


@app.post("/partials/config/usuarios/{matricula}/edit", response_class=HTMLResponse)
async def config_usuario_edit_submit(
    request: Request,
    matricula: str,
    nivel: str = Form(...),
    email: str = Form(default=""),
):
    user, err = _require_user_htmx(request)
    if err is not None or user is None:
        return err or HTMLResponse(status_code=401)
    if user.get("nivel") != "ADM":
        return HTMLResponse('<div class="alert alert-err">Acesso restrito.</div>', status_code=403)
    ok_n = db_manager.alterar_nivel_usuario(matricula, nivel.strip())
    ok_m = db_manager.atualizar_email_usuario(matricula, email.strip().lower())
    ctx = _render_usuarios_ctx(
        user["matricula"],
        msg_ok=f"Dados de {matricula} atualizados com sucesso!" if (ok_n and ok_m) else None,
        msg_err=None if (ok_n and ok_m) else "Erro ao atualizar usuário.",
    )
    return templates.TemplateResponse(request, "partials/config_usuarios.html", ctx)


@app.post("/partials/config/usuarios/{matricula}/reset", response_class=HTMLResponse)
async def config_usuario_reset(request: Request, matricula: str):
    user, err = _require_user_htmx(request)
    if err is not None or user is None:
        return err or HTMLResponse(status_code=401)
    if user.get("nivel") != "ADM":
        return HTMLResponse('<div class="alert alert-err">Acesso restrito.</div>', status_code=403)
    ok = db_manager.resetar_senha(matricula)
    ctx = _render_usuarios_ctx(
        user["matricula"],
        msg_ok=f"Senha de {matricula} resetada para 12345." if ok else None,
        msg_err=None if ok else "Erro ao resetar senha.",
    )
    return templates.TemplateResponse(request, "partials/config_usuarios.html", ctx)


@app.post("/partials/config/usuarios/{matricula}/delete", response_class=HTMLResponse)
async def config_usuario_delete(request: Request, matricula: str):
    user, err = _require_user_htmx(request)
    if err is not None or user is None:
        return err or HTMLResponse(status_code=401)
    if user.get("nivel") != "ADM":
        return HTMLResponse('<div class="alert alert-err">Acesso restrito.</div>', status_code=403)
    if matricula.lower() == user["matricula"].lower():
        ctx = _render_usuarios_ctx(user["matricula"], msg_err="Não é possível remover o próprio usuário logado.")
    else:
        ok = db_manager.deletar_usuario(matricula)
        ctx = _render_usuarios_ctx(
            user["matricula"],
            msg_ok=f"Usuário {matricula} removido!" if ok else None,
            msg_err=None if ok else "Erro ao remover usuário.",
        )
    return templates.TemplateResponse(request, "partials/config_usuarios.html", ctx)


def _get_escala_ctx(adm_mat: str, q: str = "", force_reload: bool = False, msg_ok: str | None = None, msg_err: str | None = None, msg_info: str | None = None) -> dict:
    todas_regioes = db_manager.get_regioes_disponiveis_data() or []
    df_map = db_manager.get_mapeamento_regioes()
    df_users = db_manager.listar_usuarios()

    if df_users is not None and not df_users.empty:
        df_ativos = df_users[~df_users["nome"].str.contains("desligado", case=False, na=False)].copy()
        df_ativos["primeiro_nome"] = df_ativos["nome"].str.strip().str.split().str[0].str.upper()
        map_qtd = df_map.groupby("matricula")["sigla_regiao"].count().to_dict() if not df_map.empty else {}
        df_ativos["qtd_reg"] = df_ativos["matricula"].astype(str).str.strip().map(lambda m: map_qtd.get(m, 0))
        df_ativos["tem_reg"] = df_ativos["qtd_reg"] > 0
        df_ativos = df_ativos.sort_values(by=["tem_reg", "primeiro_nome", "nome"], ascending=[False, True, True]).reset_index(drop=True)
    else:
        df_ativos = pd.DataFrame(columns=["matricula", "nome", "nivel"])

    map_display = formatar_nome_exibicao(df_ativos)
    if force_reload or adm_mat not in _ADMIN_SLOTS_DRAFT:
        slots_dict: dict[str, list[str]] = {}
        for _, u in df_ativos.iterrows():
            mat = str(u["matricula"]).strip()
            regs = df_map[df_map["matricula"] == mat]["sigla_regiao"].tolist() if not df_map.empty else []
            sl = [r for r in regs][:4]
            while len(sl) < 4:
                sl.append("—")
            slots_dict[mat] = sl
        _ADMIN_SLOTS_DRAFT[adm_mat] = slots_dict
    else:
        slots_dict = _ADMIN_SLOTS_DRAFT[adm_mat]
        for _, u in df_ativos.iterrows():
            mat = str(u["matricula"]).strip()
            if mat not in slots_dict:
                slots_dict[mat] = ["—", "—", "—", "—"]

    ocupadas = {s for sl in slots_dict.values() for s in sl if s and s != "—"}
    livres = sorted([r for r in todas_regioes if r not in ocupadas])

    if q.strip():
        termo = q.strip().lower()
        df_exib = df_ativos[
            df_ativos["nome"].astype(str).str.lower().str.contains(termo, na=False)
            | df_ativos["matricula"].astype(str).str.lower().str.contains(termo, na=False)
        ]
    else:
        df_exib = df_ativos

    tecnicos = []
    for _, r in df_exib.iterrows():
        mat = str(r["matricula"]).strip()
        tecnicos.append({
            "matricula": mat,
            "nome_completo": str(r["nome"]).strip(),
            "nome_disp": map_display.get(mat, str(r["nome"]).strip()),
            "slots": slots_dict.get(mat, ["—", "—", "—", "—"]),
        })

    return {
        "tecnicos": tecnicos,
        "total_regioes": len(todas_regioes),
        "total_ocupadas": len(ocupadas),
        "regioes_livres": livres,
        "q": q,
        "msg_ok": msg_ok,
        "msg_err": msg_err,
        "msg_info": msg_info,
    }


@app.get("/partials/config/escala", response_class=HTMLResponse)
async def config_escala_view(request: Request, q: str = Query(default="")):
    user, err = _require_user_htmx(request)
    if err is not None or user is None:
        return err or HTMLResponse(status_code=401)
    if user.get("nivel") != "ADM":
        return HTMLResponse('<div class="alert alert-err">Acesso restrito.</div>', status_code=403)
    return templates.TemplateResponse(request, "partials/config_escala.html", _get_escala_ctx(user["matricula"], q=q))


@app.post("/partials/config/escala/slot", response_class=HTMLResponse)
async def config_escala_slot(
    request: Request,
    matricula: str = Form(...),
    slot_idx: int = Form(...),
    valor: str = Form(default=""),
    q: str = Form(default=""),
):
    user, err = _require_user_htmx(request)
    if err is not None or user is None:
        return err or HTMLResponse(status_code=401)
    if user.get("nivel") != "ADM":
        return HTMLResponse('<div class="alert alert-err">Acesso restrito.</div>', status_code=403)
    _get_escala_ctx(user["matricula"])
    slots_dict = _ADMIN_SLOTS_DRAFT[user["matricula"]]
    digitado = valor.strip().upper()
    novo_val = "—" if (not digitado or digitado in ("-", "—")) else digitado
    desocupados = aplicar_transferencia_slot(slots_dict, matricula, slot_idx, novo_val)
    msg_info = None
    if desocupados and novo_val != "—":
        msg_info = f"Região {novo_val} transferida automaticamente para {matricula}."
    return templates.TemplateResponse(request, "partials/config_escala.html", _get_escala_ctx(user["matricula"], q=q, msg_info=msg_info))


@app.post("/partials/config/escala/save", response_class=HTMLResponse)
async def config_escala_save(request: Request):
    user, err = _require_user_htmx(request)
    if err is not None or user is None:
        return err or HTMLResponse(status_code=401)
    if user.get("nivel") != "ADM":
        return HTMLResponse('<div class="alert alert-err">Acesso restrito.</div>', status_code=403)
    _get_escala_ctx(user["matricula"])
    ok = db_manager.salvar_escala_global(_ADMIN_SLOTS_DRAFT[user["matricula"]])
    data_engine.invalidate_cache()
    if ok:
        ctx = _get_escala_ctx(user["matricula"], force_reload=True, msg_ok="Escala de regiões salva com sucesso!")
    else:
        ctx = _get_escala_ctx(user["matricula"], msg_err="Ocorreu um erro ao salvar algumas regiões.")
    return templates.TemplateResponse(request, "partials/config_escala.html", ctx)


@app.post("/partials/config/escala/reload", response_class=HTMLResponse)
async def config_escala_reload(request: Request):
    user, err = _require_user_htmx(request)
    if err is not None or user is None:
        return err or HTMLResponse(status_code=401)
    if user.get("nivel") != "ADM":
        return HTMLResponse('<div class="alert alert-err">Acesso restrito.</div>', status_code=403)
    ctx = _get_escala_ctx(user["matricula"], force_reload=True, msg_info="Atribuições recarregadas do banco de dados.")
    return templates.TemplateResponse(request, "partials/config_escala.html", ctx)
