from dataclasses import dataclass
from datetime import date, datetime, timedelta
import glob
import os
import threading
import time
from typing import Any

import numpy as np
import pandas as pd

import db_manager

ICONS = {
    "timer": '<path d="M12 22C17.5228 22 22 17.5228 22 12C22 6.47715 17.5228 2 12 2C6.47715 2 2 6.47715 2 12C2 17.5228 6.47715 22 12 22Z" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M12 7V12L15 15" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>',
    "flash": '<path d="M13 2L3 14H12L11 22L21 10H12L13 2Z" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>',
    "tick": '<path d="M12 22C17.5228 22 22 17.5228 22 12C22 6.47715 17.5228 2 12 2C6.47715 2 2 6.47715 2 12C2 17.5228 6.47715 22 12 22Z" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M7.75 12L10.58 14.83L16.25 9.17" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>',
    "info": '<path d="M12 22C17.5228 22 22 17.5228 22 12C22 6.47715 17.5228 2 12 2C6.47715 2 2 6.47715 2 12C2 17.5228 6.47715 22 12 22Z" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M12 8V13" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M11.9941 16H12.0031" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>',
    "people": '<path d="M12 11C14.2091 11 16 9.20914 16 7C16 4.79086 14.2091 3 12 3C9.79086 3 8 4.79086 8 7C8 9.20914 9.79086 11 12 11Z" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M6 21V19C6 16.7909 7.79086 15 10 15H14C16.2091 15 18 16.7909 18 19V21" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>',
    "edit": '<path d="M11 4H4C3.46957 4 2.96086 4.21071 2.58579 4.58579C2.21071 4.96086 2 5.46957 2 6V20C2 20.5304 2.21071 21.0391 2.58579 21.4142C2.96086 21.7893 3.46957 22 4 22H18C18.5304 22 19.0391 21.7893 19.4142 21.4142C19.7893 21.0391 20 20.5304 20 20V13" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M18.5 2.5C18.8978 2.10217 19.4374 1.87868 20 1.87868C20.5626 1.87868 21.1022 2.10217 21.5 2.5C21.8978 2.89782 22.1213 3.43739 22.1213 4C22.1213 4.56261 21.8978 5.10218 21.5 5.5L12 15L8 16L9 12L18.5 2.5Z" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>',
    "danger": '<path d="M12 9V14" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M12 21.41H5.94C2.47 21.41 1.02 18.93 2.74 15.9L5.83 10.45L8.92 5.01C10.61 2.03 13.39 2.03 15.08 5.01L18.17 10.45L21.26 15.9C22.98 18.93 21.52 21.41 18.06 21.41H12V21.41Z" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M11.9941 17H12.0031" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>',
}

FERIADOS_BASE = [
    "2024-01-01", "2024-02-12", "2024-02-13", "2024-03-29", "2024-04-21",
    "2024-05-01", "2024-05-30", "2024-09-07", "2024-10-12", "2024-11-02",
    "2024-11-15", "2024-11-20", "2024-12-25",
    "2025-01-01", "2025-03-03", "2025-03-04", "2025-03-05", "2025-04-18",
    "2025-04-21", "2025-05-01", "2025-05-02", "2025-06-19", "2025-06-20",
    "2025-08-15", "2025-09-07", "2025-10-12", "2025-11-02", "2025-11-15",
    "2025-11-20", "2025-11-21", "2025-12-24", "2025-12-25", "2025-12-26",
    "2025-12-31",
    "2026-01-01", "2026-01-02", "2026-02-16", "2026-02-17", "2026-02-18",
    "2026-04-03", "2026-04-20", "2026-04-21", "2026-05-01", "2026-06-04",
    "2026-08-15", "2026-09-07", "2026-10-12", "2026-11-02", "2026-11-15",
    "2026-11-20", "2026-12-07", "2026-12-08", "2026-12-24", "2026-12-25", "2026-12-31",
    "2027-01-01", "2027-02-08", "2027-02-09", "2027-02-10", "2027-03-26",
    "2027-04-21", "2027-05-01", "2027-05-27", "2027-08-15", "2027-09-07",
    "2027-10-12", "2027-11-02", "2027-11-15", "2027-11-20", "2027-12-08",
    "2027-12-24", "2027-12-25", "2027-12-31",
]

_FERIADOS_NP = np.array(FERIADOS_BASE, dtype="datetime64[D]")
_CACHE_LOCK = threading.Lock()
_CACHE_TTL = 300.0
_CACHE_STATE: dict[str, Any] = {"ts": 0.0, "bundle": None}


@dataclass
class DatasetBundle:
    df: pd.DataFrame | None
    col_malha: str | None
    col_regiao: str | None
    col_situacao: str | None
    col_urgencia: str | None
    col_filtro_data: str | None
    col_sol: str | None
    data_extracao: datetime | None
    hoje_date: date
    min_date: date
    max_date: date
    default_max: date
    presets: dict
    mesao_warning: str | None = None


def calcular_dias_uteis_restantes(data_inicio):
    if pd.isnull(data_inicio):
        return None
    dt_inicio = None
    if isinstance(data_inicio, (datetime, pd.Timestamp)):
        dt_inicio = data_inicio.date()
    elif isinstance(data_inicio, date):
        dt_inicio = data_inicio
    else:
        try:
            val = pd.to_datetime(data_inicio, dayfirst=True)
            if isinstance(val, (datetime, pd.Timestamp)):
                dt_inicio = val.date()
            else:
                return None
        except Exception:
            return None
    if dt_inicio is None:
        return None
    hoje_date = date.today()
    try:
        hoje_util = np.busday_offset(hoje_date, 0, roll="backward", weekmask="1111100", holidays=_FERIADOS_NP)
        data_inicio_util = np.busday_offset(dt_inicio, 0, roll="backward", weekmask="1111100", holidays=_FERIADOS_NP)
        return int(np.busday_count(hoje_util, data_inicio_util, weekmask="1111100", holidays=_FERIADOS_NP))
    except Exception:
        return None


def verificar_status_atraso(row):
    situacao = str(row.get("Situação", "")).upper()
    is_aprovada = "APROVADA" in situacao or "APROVADO" in situacao
    is_elaboracao = "ELABORAÇÃO" in situacao or "ELABORACAO" in situacao
    if not is_aprovada and not is_elaboracao:
        return "Concluída/Outros"

    dias_restantes = row.get("Dias_Uteis_Restantes")
    if pd.isna(dias_restantes):
        return "Sem Data"

    urgencia = str(row.get("Urgência", "")).upper()
    if dias_restantes < 0:
        return "Atrasada"
    if "SIM" in urgencia or urgencia.strip() in ["S", "TRUE", "1"]:
        return "Urgência"

    limite_prazo = 8
    if dias_restantes > limite_prazo:
        return "No Prazo"
    if dias_restantes == limite_prazo:
        return "Alerta de Prazo" if is_aprovada else "No Prazo"
    return "Atrasada"


def encurtar_nome_responsavel(name):
    if not isinstance(name, str) or not name:
        return name
    parts = name.strip().split()
    if len(parts) >= 2:
        first = parts[0].upper()
        second = parts[1].upper()
        if first == "GABRIEL":
            if "LEANDRO" in second:
                return "Gabriel Leandro"
            if "LEONARDO" in second:
                return "Gabriel Leonardo"
        return f"{parts[0]} {parts[1][0]}."
    return name


def ajustar_fim_periodo(d_end: date) -> date:
    try:
        prox_du = pd.to_datetime(
            np.busday_offset(d_end, 1, roll="forward", weekmask="1111100", holidays=_FERIADOS_NP)
        ).date()
        return prox_du - timedelta(days=1)
    except Exception:
        return d_end


def get_period_presets(hoje_date: date, max_date: date) -> dict:
    try:
        def _du(offset: int) -> date:
            return ajustar_fim_periodo(
                pd.to_datetime(
                    np.busday_offset(hoje_date, offset, roll="forward", weekmask="1111100", holidays=_FERIADOS_NP)
                ).date()
            )
        date_du8, date_du9, date_du10, date_du11 = _du(8), _du(9), _du(10), _du(11)
        date_du30, date_du60 = _du(30), _du(60)
    except Exception:
        date_du8 = ajustar_fim_periodo(hoje_date + timedelta(days=10))
        date_du9 = ajustar_fim_periodo(hoje_date + timedelta(days=11))
        date_du10 = ajustar_fim_periodo(hoje_date + timedelta(days=12))
        date_du11 = ajustar_fim_periodo(hoje_date + timedelta(days=13))
        date_du30 = ajustar_fim_periodo(hoje_date + timedelta(days=42))
        date_du60 = ajustar_fim_periodo(hoje_date + timedelta(days=84))

    return {
        "8D": (hoje_date, date_du8),
        "9D": (hoje_date, date_du9),
        "10D": (hoje_date, date_du10),
        "11D": (hoje_date, date_du11),
        "30D": (hoje_date, date_du30),
        "60D": (hoje_date, date_du60),
        "TODOS": (hoje_date, max(max_date, date_du11)),
    }


def _reconciliar_mesao(df: pd.DataFrame, col_situacao: str | None) -> tuple[pd.DataFrame, str | None]:
    mesao_warning = None
    try:
        try:
            from dotenv import load_dotenv
            load_dotenv()
        except ImportError:
            pass
        hoje = datetime.now()
        pasta_mesao = os.environ.get("CCP_MESAO_DIARIO_PATH")
        if not pasta_mesao or not os.path.exists(pasta_mesao):
            _cands = [
                r"\\SACORPARQ1.cemig.ad.corp\GROUPS\IT\ODCO\PROGRAMACAO_MT\Mesao_Diario",
                r"\\SACORPARQ1\GROUPS\IT\ODCO\PROGRAMACAO_MT\Mesao_Diario",
                r"I:\IT\ODCO\PROGRAMACAO_MT\Mesao_Diario",
            ]
            pasta_mesao = next((p for p in _cands if os.path.exists(p)), _cands[0])

        arquivo_hj = os.path.join(pasta_mesao, f"Mesao_{hoje.strftime('%d_%m_%y')}.xlsx")
        arquivo_alvo = arquivo_hj if os.path.exists(arquivo_hj) else None
        if not arquivo_alvo and os.path.exists(pasta_mesao):
            arqs = glob.glob(os.path.join(pasta_mesao, "Mesao_*.xlsx"))
            if arqs:
                arquivo_alvo = max(arqs, key=os.path.getmtime)

        if arquivo_alvo:
            df_mesao = pd.read_excel(arquivo_alvo)
            if "Solicit" in str(df_mesao.columns.tolist()):
                col_sol_db = next((c for c in df.columns if "Solicit" in c and "Status" not in c), df.columns[0])
                col_sol_ms = next((c for c in df_mesao.columns if "Solicit" in c and "Status" not in c), df_mesao.columns[0])
                if col_sol_ms in df_mesao.columns and col_sol_db in df.columns:
                    df["Solicitação_Merge"] = df[col_sol_db].astype(str).str.strip().str.lstrip("0")
                    df_mesao["Solicitação_Merge"] = df_mesao[col_sol_ms].astype(str).str.strip().str.lstrip("0")

                    cols_ms = ["Solicitação_Merge"]
                    if "Peso" in df_mesao.columns:
                        cols_ms.append("Peso")
                    if "Clientes" in df_mesao.columns:
                        cols_ms.append("Clientes")
                    elif "Cliente" in df_mesao.columns:
                        df_mesao.rename(columns={"Cliente": "Clientes"}, inplace=True)
                        cols_ms.append("Clientes")
                    if "CHI" in df_mesao.columns:
                        cols_ms.append("CHI")
                    if "PLE" in df_mesao.columns:
                        cols_ms.append("PLE")
                    for var_gd in ["Obra GD", "OBRA GD", "OBRA_GD", "GD"]:
                        if var_gd in df_mesao.columns:
                            df_mesao.rename(columns={var_gd: "OBRA GD"}, inplace=True)
                            cols_ms.append("OBRA GD")
                            break

                    col_status_ms = next((c for c in df_mesao.columns if "status" in c.lower() and "solic" in c.lower()), None)
                    if col_status_ms:
                        df_mesao["_status_ms_clean"] = df_mesao[col_status_ms].astype(str).str.strip().str.upper()
                        cols_ms.append("_status_ms_clean")

                    df_ms_sub = df_mesao[cols_ms].drop_duplicates(subset=["Solicitação_Merge"])
                    df = pd.merge(df, df_ms_sub, on="Solicitação_Merge", how="left")
                    df.drop(columns=["Solicitação_Merge"], inplace=True)

                    if "_status_ms_clean" in df.columns:
                        mask_rep = df["_status_ms_clean"].str.contains("REPROVAD|CANCELAD", na=False)
                        if mask_rep.any():
                            tcol = col_situacao if (col_situacao and col_situacao in df.columns) else next((c for c in df.columns if "situa" in c.lower()), None)
                            if tcol:
                                df.loc[mask_rep, tcol] = df.loc[mask_rep, "_status_ms_clean"]
                        df.drop(columns=["_status_ms_clean"], inplace=True)

                    for base_c in ["CHI", "Peso", "Clientes", "OBRA GD", "PLE"]:
                        cx, cy = f"{base_c}_x", f"{base_c}_y"
                        if cy in df.columns and cx in df.columns:
                            df[base_c] = df[cy].combine_first(df[cx])
                            df.drop(columns=[cx, cy], inplace=True)
                        elif cx in df.columns and base_c not in df.columns:
                            df.rename(columns={cx: base_c}, inplace=True)
                        elif cy in df.columns and base_c not in df.columns:
                            df.rename(columns={cy: base_c}, inplace=True)

                if "Peso" in df.columns:
                    peso_num = pd.to_numeric(df["Peso"], errors="coerce").fillna(0)
                    df["Peso"] = peso_num.astype(int).astype(str)
                    if "PLE" in df.columns:
                        mask_ple = df["PLE"].notna() & (df["PLE"].astype(str).str.strip() != "") & (df["PLE"].astype(str).str.strip().str.upper() != "NAN")
                        mask_p0 = df["Peso"] == "0"
                        df.loc[mask_p0 & mask_ple, "Peso"] = df.loc[mask_p0 & mask_ple, "PLE"].astype(str).str.strip()
                        df.drop(columns=["PLE"], inplace=True)

                if "Clientes" in df.columns:
                    df["Clientes"] = pd.to_numeric(df["Clientes"], errors="coerce").fillna(0).round().astype(int)
                if "CHI" in df.columns:
                    df["CHI"] = pd.to_numeric(df["CHI"], errors="coerce").fillna(0).round().astype(int)
                if "OBRA GD" in df.columns:
                    df["OBRA GD"] = df["OBRA GD"].fillna("")
    except Exception as e:
        mesao_warning = str(e)

    for base_c in ["CHI", "Peso", "Clientes", "OBRA GD", "PLE"]:
        cx, cy = f"{base_c}_x", f"{base_c}_y"
        if cy in df.columns and cx in df.columns:
            df[base_c] = df[cy].combine_first(df[cx])
            df.drop(columns=[cx, cy], inplace=True)
        elif cx in df.columns and base_c not in df.columns:
            df.rename(columns={cx: base_c}, inplace=True)
        elif cy in df.columns and base_c not in df.columns:
            df.rename(columns={cy: base_c}, inplace=True)

    if "CHI" in df.columns:
        df["CHI"] = pd.to_numeric(df["CHI"], errors="coerce").fillna(0).round().astype(int)
    if "Clientes" in df.columns:
        df["Clientes"] = pd.to_numeric(df["Clientes"], errors="coerce").fillna(0).round().astype(int)

    return df, mesao_warning


def _load_bundle_uncached() -> DatasetBundle:
    hoje_date = pd.Timestamp.now().normalize().date()
    arquivo_mais_recente = None
    df = db_manager.carregar_dados_recentes()

    if df is None or df.empty:
        arquivos = glob.glob(os.path.join("relatorios", "relatorio_demanda_*.xlsx")) if os.path.exists("relatorios") else []
        if not arquivos:
            arquivos = glob.glob("relatorio_demanda_*.xlsx")
        if arquivos:
            arquivo_mais_recente = max(arquivos, key=os.path.getctime)
            try:
                df = pd.read_excel(arquivo_mais_recente)
            except Exception:
                df = None

    if df is None or df.empty:
        presets = get_period_presets(hoje_date, hoje_date)
        return DatasetBundle(None, None, None, None, None, None, None, None, hoje_date, hoje_date, hoje_date, presets["11D"][1], presets)

    df = df.copy()
    col_data = next((c for c in df.columns if "início" in c.lower() or "inicio" in c.lower()), None)
    if not col_data:
        presets = get_period_presets(hoje_date, hoje_date)
        return DatasetBundle(None, None, None, None, None, None, None, None, hoje_date, hoje_date, hoje_date, presets["11D"][1], presets)

    df[col_data] = pd.to_datetime(df[col_data], dayfirst=True, errors="coerce")
    df["Dias_Uteis_Restantes"] = df[col_data].apply(calcular_dias_uteis_restantes)

    cols = df.columns.tolist()
    col_malha = "Ref_Malha" if "Ref_Malha" in cols else ("Malha" if "Malha" in cols else cols[0])
    col_regiao = "Ref_Regiao" if "Ref_Regiao" in cols else ("Região" if "Região" in cols else cols[1])
    col_situacao = next((c for c in cols if "situa" in c.lower()), None)
    col_urgencia = next((c for c in cols if "urg" in c.lower()), None)
    col_finalidade = next((c for c in cols if "finalidade" in c.lower()), None)

    if col_malha in df.columns:
        df[col_malha] = df[col_malha].fillna("Não Definida").astype(str)
    if col_regiao in df.columns:
        df[col_regiao] = df[col_regiao].fillna("Não Definida").astype(str)
    if "Responsavel" in df.columns:
        df["Responsavel"] = df["Responsavel"].fillna("Não Atribuído").astype(str)

    df["Finalidade"] = df[col_finalidade] if col_finalidade else ""
    df["Situação"] = df[col_situacao] if col_situacao else ""
    df["Urgência"] = df[col_urgencia] if col_urgencia else ""
    df["Status_Prazo"] = df.apply(verificar_status_atraso, axis=1)

    data_extracao = datetime.now()
    if "Data_Extracao" in df.columns:
        try:
            data_extracao = pd.to_datetime(df["Data_Extracao"].iloc[0]).to_pydatetime()
        except Exception:
            pass
    elif arquivo_mais_recente and os.path.exists(arquivo_mais_recente):
        try:
            data_extracao = datetime.fromtimestamp(os.path.getmtime(arquivo_mais_recente))
        except Exception:
            pass

    df, mesao_warning = _reconciliar_mesao(df, col_situacao)

    for flag_col in ("Tem_Email_DECP", "Tem_Email"):
        if flag_col not in df.columns:
            df[flag_col] = False
        else:
            df[flag_col] = df[flag_col].fillna(False).astype(bool)

    if col_situacao and col_situacao in df.columns:
        df["Is_Elaboracao"] = df[col_situacao].astype(str).str.upper().str.contains("ELABORAÇÃO|ELABORACAO")
        df["Is_Aprovada"] = df[col_situacao].astype(str).str.upper().str.contains("APROVADA|APROVADO")
    else:
        df["Is_Elaboracao"] = False
        df["Is_Aprovada"] = False

    # Mapeamento global de responsável (Região -> Resp. Manobra -> Travas)
    df["temp_sigla"] = df[col_regiao].astype(str).str.strip().str[:2].str.upper()
    df_map = db_manager.get_mapeamento_regioes()
    if not df_map.empty:
        df = df.merge(df_map[["sigla_regiao", "responsavel", "matricula"]], left_on="temp_sigla", right_on="sigla_regiao", how="left")
        df["Responsavel_Regiao"] = df["responsavel"].fillna("Não Atribuído")
        df["Matricula_Regiao"] = df["matricula"]
        df = df.drop(columns=["temp_sigla", "sigla_regiao", "responsavel", "matricula"])
    else:
        df["Responsavel_Regiao"] = "Não Atribuído"
        df["Matricula_Regiao"] = None
        df = df.drop(columns=["temp_sigla"])

    col_sol = next((c for c in df.columns if "Solicit" in c and "Status" not in c), df.columns[0])
    col_resp_manobra = next((c for c in df.columns if "resp" in c.lower() and "manobra" in c.lower()), None)
    mapa_mat_nome = db_manager.get_mapa_matricula_nome()

    def _extrair_manobra(val):
        if pd.isna(val):
            return None, None
        v_clean = db_manager.normalizar_matricula(str(val).strip())
        if v_clean and v_clean != "-" and len(v_clean) >= 4 and not v_clean.upper().startswith("NÃO") and v_clean.lower() not in db_manager.MATRICULAS_AVISO:
            nome_encontrado = mapa_mat_nome.get(v_clean.lower())
            if nome_encontrado:
                return v_clean, nome_encontrado
        return None, None

    if col_resp_manobra and not df.empty:
        tups = df[col_resp_manobra].apply(_extrair_manobra)
        df["Matricula_Manobra"] = [t[0] for t in tups]
        df["Responsavel_Manobra"] = [t[1] for t in tups]
    else:
        df["Matricula_Manobra"] = None
        df["Responsavel_Manobra"] = None

    df_travadas = db_manager.get_solicitacoes_travadas()
    if not df_travadas.empty:
        df["Solicitacao_str"] = df[col_sol].astype(str).str.strip()
        df = df.merge(df_travadas, left_on="Solicitacao_str", right_on="solicitacao", how="left")
        df["Responsavel"] = df["Responsavel_Manobra"].combine_first(df["responsavel_travado"]).fillna(df["Responsavel_Regiao"])
        df["Matricula"] = df["Matricula_Manobra"].combine_first(df["matricula_travada"]).fillna(df["Matricula_Regiao"])
        df = df.drop(columns=["Solicitacao_str", "solicitacao", "responsavel_travado", "matricula_travada"])
    else:
        df["Responsavel"] = df["Responsavel_Regiao"].where(pd.isna(df["Responsavel_Manobra"]), df["Responsavel_Manobra"])
        df["Matricula"] = df["Matricula_Regiao"].where(pd.isna(df["Matricula_Manobra"]), df["Matricula_Manobra"])

    df.drop(columns=["Matricula_Manobra", "Responsavel_Manobra"], inplace=True, errors="ignore")

    col_alim_b = next((c for c in df.columns if "alim" in c.lower()), None)
    res_conj_b = db_manager.carregar_conjuntos_restritos()
    if col_alim_b and res_conj_b[1] and not df.empty:
        df["Is_Conjunto_Restrito"] = [
            db_manager.obter_status_restricao_alimentador(al, rg, conjuntos_res=res_conj_b) in ("RESTRITO", "CONFERIR BI!")
            for al, rg in zip(df[col_alim_b], df[col_regiao])
        ]
    else:
        df["Is_Conjunto_Restrito"] = False

    if db_manager.is_server_mode():
        try:
            solicitacoes_ja_travadas = df_travadas["solicitacao"].tolist() if not df_travadas.empty else []
            para_travar = df[(df["Is_Elaboracao"] == True) & (df["Matricula"].notna())]
            if not para_travar.empty:
                db_manager.travar_solicitacoes(para_travar[[col_sol, "Matricula"]].rename(columns={col_sol: "Solicitação"}))
            sols_elab = df[df["Is_Elaboracao"] == True][col_sol].astype(str).str.strip().tolist()
            travas_rem = [s for s in solicitacoes_ja_travadas if s not in sols_elab]
            if travas_rem:
                db_manager.destravar_solicitacoes(travas_rem)
            db_manager.registrar_snapshot_pendentes(df)
        except Exception:
            pass

    col_filtro_data = next((c for c in df.columns if "inicio" in c.lower() or "início" in c.lower()), col_data)
    if col_filtro_data != col_data:
        df[col_filtro_data] = pd.to_datetime(df[col_filtro_data], dayfirst=True, errors="coerce")

    min_dt = df[col_filtro_data].min()
    max_dt = df[col_filtro_data].max()
    min_date = min_dt.date() if not pd.isna(min_dt) else hoje_date
    max_date = max_dt.date() if not pd.isna(max_dt) else hoje_date
    if min_date > max_date:
        min_date = max_date

    presets = get_period_presets(hoje_date, max_date)
    default_max = presets["11D"][1]

    return DatasetBundle(
        df=df,
        col_malha=col_malha,
        col_regiao=col_regiao,
        col_situacao=col_situacao,
        col_urgencia=col_urgencia,
        col_filtro_data=col_filtro_data,
        col_sol=col_sol,
        data_extracao=data_extracao,
        hoje_date=hoje_date,
        min_date=min_date,
        max_date=max_date,
        default_max=default_max,
        presets=presets,
        mesao_warning=mesao_warning,
    )


def get_dataset(force_refresh: bool = False) -> DatasetBundle:
    with _CACHE_LOCK:
        now = time.monotonic()
        if not force_refresh and _CACHE_STATE["bundle"] is not None and (now - _CACHE_STATE["ts"]) < _CACHE_TTL:
            return _CACHE_STATE["bundle"]
        bundle = _load_bundle_uncached()
        _CACHE_STATE["bundle"] = bundle
        _CACHE_STATE["ts"] = time.monotonic()
        return bundle


def invalidate_cache():
    with _CACHE_LOCK:
        _CACHE_STATE["ts"] = 0.0
        _CACHE_STATE["bundle"] = None
    try:
        db_manager.limpar_cache_dados()
    except Exception:
        pass


def _apply_email_overrides(df: pd.DataFrame, col_sol: str | None, email_overrides: dict | None) -> pd.DataFrame:
    if not email_overrides or not col_sol or col_sol not in df.columns:
        return df
    df = df.copy()
    decp_ov = email_overrides.get("map_email_decp") or {}
    urg_ov = email_overrides.get("map_email_urgencia") or {}
    if decp_ov:
        s_col = df[col_sol].astype(str)
        for sol_k, has_em in decp_ov.items():
            df.loc[s_col == str(sol_k), "Tem_Email_DECP"] = bool(has_em)
    if urg_ov:
        s_col = df[col_sol].astype(str)
        for sol_k, has_em in urg_ov.items():
            df.loc[s_col == str(sol_k), "Tem_Email"] = bool(has_em)
    return df


def compute_filtered_and_kpis(
    bundle: DatasetBundle,
    user: dict,
    start_date: date | None = None,
    end_date: date | None = None,
    regiao: str | list[str] | None = None,
    responsavel: str | list[str] | None = None,
    email_overrides: dict | None = None,
) -> dict:
    if bundle.df is None or bundle.df.empty:
        return {"df_filtered": pd.DataFrame(), "cards": [], "kpi_dfs": {}}

    df = _apply_email_overrides(bundle.df, bundle.col_sol, email_overrides)

    if user.get("nivel") == "Usuario" and user.get("nome"):
        if user["nome"] in df["Responsavel"].unique():
            df = df[df["Responsavel"] == user["nome"]]

    if responsavel:
        resp_list = [responsavel] if isinstance(responsavel, str) else list(responsavel)
        resp_clean = [r.strip() for r in resp_list if r and r.strip() not in ("Todos", "Todos (Visão Global)")]
        if resp_clean:
            df = df[df["Responsavel"].isin(resp_clean)]

    if regiao and bundle.col_regiao in df.columns:
        reg_list = [regiao] if isinstance(regiao, str) else list(regiao)
        reg_clean = [r.strip() for r in reg_list if r and r.strip() not in ("Todas", "Todas (Visão Global)")]
        if reg_clean:
            col_s = df[bundle.col_regiao].astype(str).str.strip().str.upper()
            mask_reg = pd.Series(False, index=df.index)
            for r_item in reg_clean:
                ru = r_item.upper()
                mask_reg = mask_reg | (col_s == ru) | col_s.str.startswith(ru)
            df = df[mask_reg]

    s_dt = start_date or bundle.hoje_date
    e_dt = end_date or bundle.default_max
    if bundle.col_filtro_data and bundle.col_filtro_data in df.columns:
        dt_series = df[bundle.col_filtro_data].dt.date
        mask_date = (dt_series >= s_dt) & (dt_series <= e_dt)
        mask_backlog = (df["Is_Aprovada"] | df["Is_Elaboracao"]) & (dt_series < s_dt)
        df_filtered = df.loc[mask_date | mask_backlog].copy()
    else:
        df_filtered = df.copy()

    mask_aprovada = (df_filtered["Is_Aprovada"] == True) if "Is_Aprovada" in df_filtered.columns else pd.Series(True, index=df_filtered.index)
    df_atrasadas = df_filtered[mask_aprovada & (df_filtered["Status_Prazo"] == "Atrasada")]
    df_urgencia = df_filtered[mask_aprovada & (df_filtered["Status_Prazo"] == "Urgência")]
    df_alerta = df_filtered[df_filtered["Status_Prazo"] == "Alerta de Prazo"]
    df_aprovadas = df_filtered[mask_aprovada]
    df_elaboracao = df_filtered[df_filtered["Is_Elaboracao"] == True]

    col_chi = next((c for c in df_filtered.columns if c.strip().upper() == "CHI" or c.startswith("CHI")), None)
    if col_chi:
        df_chi_critico = df_filtered[mask_aprovada & (pd.to_numeric(df_filtered[col_chi], errors="coerce").fillna(0) >= 1500)]
    else:
        df_chi_critico = df_filtered.iloc[0:0]

    if "Is_Conjunto_Restrito" in df_filtered.columns:
        df_conjunto_restrito = df_filtered[mask_aprovada & (df_filtered["Is_Conjunto_Restrito"] == True)]
    else:
        df_conjunto_restrito = df_filtered.iloc[0:0]

    total = len(df_filtered)
    qtd_atr = len(df_atrasadas)
    qtd_urg = len(df_urgencia)
    qtd_alerta = len(df_alerta)

    if total > 0 and db_manager.is_server_mode():
        try:
            df_hist = db_manager.get_historico_kpis(dias=1)
            hoje_iso = date.today().isoformat()
            needs_upd = df_hist.empty or (df_hist.iloc[0]["data_ref"] != hoje_iso)
            if needs_upd:
                db_manager.salvar_kpi_diario({
                    "total": total,
                    "atrasadas": qtd_atr,
                    "alertas": qtd_alerta,
                    "urgencias": qtd_urg,
                    "no_prazo": total - qtd_atr,
                })
        except Exception:
            pass

    kpi_dfs = {
        "total": ("Total Geral", df_filtered),
        "atrasadas": ("Solicitações Atrasadas", df_atrasadas),
        "urgencia": ("Foras do Prazo (Caixa)", df_urgencia),
        "dec": ("Solicitações no Limite do DEC (CHI ≥ 1500)", df_chi_critico),
        "restrito": ("Solicitações em Conjunto Restrito", df_conjunto_restrito),
        "aviso8d": ("8 dias - Prazo p/ Enviar Aviso", df_alerta),
        "elaboracao": ("Total Em elaboração", df_elaboracao),
        "aprovadas": ("Total de Aprovadas", df_aprovadas),
    }

    cards = [
        {"slug": "total", "title": "Total Geral", "btn_label": "Total Geral", "value": total, "icon": ICONS["people"], "accent_cls": "accent-blue"},
        {"slug": "atrasadas", "title": "Solicitações Atrasadas", "btn_label": "Atrasadas", "value": qtd_atr, "icon": ICONS["timer"], "accent_cls": "accent-red"},
        {"slug": "urgencia", "title": "Foras do Prazo (Caixa)", "btn_label": "Fora do Prazo", "value": qtd_urg, "icon": ICONS["flash"], "accent_cls": "accent-amber"},
        {"slug": "dec", "title": "Limite do DEC", "btn_label": "Limite do DEC", "value": len(df_chi_critico), "icon": ICONS["danger"], "accent_cls": "accent-orange"},
        {"slug": "restrito", "title": "Conjunto Restrito", "btn_label": "Conj. Restrito", "value": len(df_conjunto_restrito), "icon": ICONS["danger"], "accent_cls": "accent-rose"},
        {"slug": "aviso8d", "title": "8 Dias - Prazo p/ Aviso", "btn_label": "Aviso (8 dias)", "value": qtd_alerta, "icon": ICONS["info"], "accent_cls": "accent-indigo"},
        {"slug": "elaboracao", "title": "Total Em elaboração", "btn_label": "Em elaboração", "value": len(df_elaboracao), "icon": ICONS["edit"], "accent_cls": "accent-sky"},
        {"slug": "aprovadas", "title": "Total de Aprovadas", "btn_label": "Aprovadas", "value": len(df_aprovadas), "icon": ICONS["tick"], "accent_cls": "accent-emerald"},
    ]
    return {"df_filtered": df_filtered, "cards": cards, "kpi_dfs": kpi_dfs}


def get_aprovadas_paradas_tecnico(resp_d1: str, bundle: DatasetBundle | None = None, min_dias: int = 2) -> list[dict]:
    """Retorna solicitações com status APROVADA atribuídas ao técnico há mais de `min_dias` dias sem tratamento."""
    if not resp_d1:
        return []
    b = bundle or get_dataset()
    if b.df is None or b.df.empty or not b.col_sol:
        return []

    df_ap = b.df[(b.df["Is_Aprovada"] == True) & (b.df["Responsavel"] == resp_d1)].copy()
    if df_ap.empty:
        return []

    sol_keys = list({s for raw in df_ap[b.col_sol].astype(str).str.strip() if raw for s in (raw, raw.lstrip("0")) if s})
    if not sol_keys:
        return []

    nova_map: dict[str, datetime] = {}
    conn = None
    try:
        conn = db_manager.get_connection_config(read_only=True)
        cur = conn.cursor()
        placeholders = ",".join(["?"] * len(sol_keys))
        cur.execute(
            f"SELECT solicitacao, MIN(data_evento) as dt_aprov FROM eventos_diarios WHERE tipo_evento = 'NOVA' AND solicitacao IN ({placeholders}) GROUP BY solicitacao",
            sol_keys,
        )
        for sol_val, dt_raw in cur.fetchall():
            s_norm = str(sol_val).strip().lstrip("0")
            dt_v = pd.to_datetime(dt_raw, errors="coerce")
            if s_norm and pd.notna(dt_v):
                nova_map[s_norm] = dt_v.to_pydatetime().replace(tzinfo=None)
    except Exception:
        return []
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass

    hoje_dt = db_manager.get_agora_br().replace(tzinfo=None).date()
    rows: list[dict] = []
    for _, r in df_ap.iterrows():
        s_raw = str(r.get(b.col_sol, "")).strip()
        dt_aprov = nova_map.get(s_raw.lstrip("0"))
        if dt_aprov is None:
            continue
        dias_corr = (hoje_dt - dt_aprov.date()).days
        if dias_corr <= min_dias:
            continue
        try:
            dias_uteis = int(np.busday_count(dt_aprov.date(), hoje_dt, weekmask="1111100", holidays=_FERIADOS_NP))
        except Exception:
            dias_uteis = dias_corr

        dt_ini_raw = r.get(b.col_filtro_data) if b.col_filtro_data else None
        dt_ini_fmt = dt_ini_raw.strftime("%d/%m/%Y %H:%M") if pd.notna(dt_ini_raw) and hasattr(dt_ini_raw, "strftime") else "—"
        rows.append({
            "Solicitação": s_raw,
            "Região": str(r.get(b.col_regiao, "—") if b.col_regiao else "—"),
            "Data Aprovação": dt_aprov.strftime("%d/%m/%Y %H:%M"),
            "Data de Início": dt_ini_fmt,
            "Dias Corridos Parada": dias_corr,
            "Dias Úteis Parada": dias_uteis,
            "Finalidade": str(r.get("Finalidade", "—") or "—"),
        })

    rows.sort(key=lambda x: (x["Dias Corridos Parada"], x["Dias Úteis Parada"]), reverse=True)
    return rows


def build_styled_table(df_input: pd.DataFrame, col_situacao: str | None = None, email_overrides: dict | None = None, limit: int = 500) -> dict:
    if df_input is None or df_input.empty:
        return {"columns": [], "rows": [], "total_count": 0}

    df_view = df_input.copy()
    for base_c in ["CHI", "Peso", "Clientes", "OBRA GD"]:
        if base_c not in df_view.columns:
            for sfx in ["_y", "_x"]:
                cand = f"{base_c}{sfx}"
                if cand in df_view.columns:
                    df_view[base_c] = df_view[cand]
                    break

    if "Responsavel" in df_view.columns:
        df_view["Responsavel"] = df_view["Responsavel"].apply(encurtar_nome_responsavel)
    if "Responsavel_Regiao" in df_view.columns:
        df_view["Responsavel_Regiao"] = df_view["Responsavel_Regiao"].apply(encurtar_nome_responsavel)

    if not col_situacao:
        col_situacao = next((c for c in df_view.columns if "situa" in c.lower()), "Situação")

    col_solic = next((c for c in df_view.columns if "solicita" in c.lower() and "status" not in c.lower()), None)
    col_urg = next((c for c in df_view.columns if "urg" in c.lower()), None)
    col_chi = next((c for c in df_view.columns if c.strip().upper() == "CHI" or c.startswith("CHI")), "CHI")
    col_alim = next((c for c in df_view.columns if "alim" in c.lower()), None)
    col_reg = next((c for c in df_view.columns if "regi" in c.lower()), None)

    email_decp_map = {}
    email_urg_map = {}
    if col_solic:
        if "Tem_Email_DECP" in df_view.columns:
            for k, v in zip(df_view[col_solic].astype(str), df_view["Tem_Email_DECP"]):
                kc = str(k).strip()
                email_decp_map[kc] = bool(v)
                email_decp_map[kc.lstrip("0")] = bool(v)
        if "Tem_Email" in df_view.columns:
            for k, v in zip(df_view[col_solic].astype(str), df_view["Tem_Email"]):
                kc = str(k).strip()
                email_urg_map[kc] = bool(v)
                email_urg_map[kc.lstrip("0")] = bool(v)
    if email_overrides:
        for k, v in (email_overrides.get("map_email_decp") or {}).items():
            kc = str(k).strip()
            email_decp_map[kc] = bool(v)
            email_decp_map[kc.lstrip("0")] = bool(v)
        for k, v in (email_overrides.get("map_email_urgencia") or {}).items():
            kc = str(k).strip()
            email_urg_map[kc] = bool(v)
            email_urg_map[kc.lstrip("0")] = bool(v)

    def _get_conjunto(row):
        if "Conjunto" in row and str(row["Conjunto"]).strip().upper() in ["RESTRITO", "CONFERIR BI!"]:
            return str(row["Conjunto"]).strip()
        if not col_alim:
            return "—"
        return db_manager.obter_status_restricao_alimentador(row.get(col_alim, ""), row.get(col_reg, "") if col_reg else None)

    df_view["Conjunto"] = df_view.apply(_get_conjunto, axis=1)

    def _is_urg(val):
        if pd.isna(val):
            return False
        s = str(val).strip().upper()
        if s in ["SEM", "NÃO", "NAO", "N", "FALSE", "0", ""]:
            return False
        return s in ["SIM", "S", "TRUE", "1"] or "SIM" in s or s.startswith("S")

    def _get_email(row):
        sit_val = str(row.get("Situação", row.get(col_situacao, ""))).strip().upper() if col_situacao else str(row.get("Situação", "")).strip().upper()
        if "REPROVAD" in sit_val or "CANCELAD" in sit_val:
            return "—"
        chi_val = pd.to_numeric(row.get(col_chi, 0), errors="coerce")
        is_chi = pd.notna(chi_val) and chi_val >= 1500
        is_urg = _is_urg(row.get(col_urg, None) if col_urg else None)
        is_restr = str(row.get("Conjunto", "—")).strip() == "RESTRITO"
        exige_decp = is_chi or (is_restr and pd.notna(chi_val) and chi_val >= 500)

        s_raw = str(row.get(col_solic, "")).strip() if col_solic else ""
        s_trim = s_raw.lstrip("0")
        tem_decp = bool(email_decp_map.get(s_raw, False) or email_decp_map.get(s_trim, False))
        tem_urg = bool(email_urg_map.get(s_raw, False) or email_urg_map.get(s_trim, False))
        if tem_decp and tem_urg:
            return "DECP + Urgência"
        if tem_decp:
            return "DECP"
        if tem_urg:
            return "Urgência"
        if exige_decp or is_urg:
            return "Pendente"
        return "—"

    df_view["E-mail"] = df_view.apply(_get_email, axis=1)

    cols_to_hide = {
        "Sol. Vinc.", "Ações", "Tem_Email", "Tem_Email_DECP", "Data_Extracao",
        "Status_Prazo", "Is_Elaboracao", "Is_Aprovada", "Resp. Manobra",
    }
    mapa_renomear = {
        "Ref_Malha": "Malha",
        "Ref_Regiao": "Região",
        "Dias_Uteis_Restantes": "Dias uteis",
        "Responsavel_Regiao": "Responsável",
        "Matricula_Regiao": "Matrícula R.",
        "Responsavel": "Assumiu",
        "Matricula": "Matrícula A.",
        "Data de início": "Data de Início",
        "Data de inicio": "Data de Início",
        "Data de Término": "Data de Fim",
        "Data de Termino": "Data de Fim",
        "Data de término": "Data de Fim",
        "Data de termino": "Data de Fim",
    }
    df_view = df_view.rename(columns=mapa_renomear)

    ordem_prio = [
        "Solicitação", "Situação", "OBRA GD", "Peso", "Clientes", "CHI",
        "Dias uteis", "Data de Início", "Data de Fim", "E-mail",
        "Conjunto", "Urgência", "Finalidade",
    ]
    cols_ord = [c for c in ordem_prio if c in df_view.columns]
    cols_rest = [c for c in df_view.columns if c not in cols_ord and c not in cols_to_hide]
    df_view = df_view[cols_ord + cols_rest]

    for c in df_view.columns:
        if any(p in c.lower() for p in ["data", "início", "inicio", "término", "termino"]):
            try:
                dt_s = pd.to_datetime(df_view[c], dayfirst=True, errors="coerce")
                df_view[f"__sort_{c}"] = dt_s
                df_view[c] = dt_s.dt.strftime("%d/%m/%Y %H:%M").fillna("—")
            except Exception:
                pass

    sort_col = next((f"__sort_{c}" for c in df_view.columns if not c.startswith("__sort_") and ("início" in c.lower() or "inicio" in c.lower()) and f"__sort_{c}" in df_view.columns), None)
    if sort_col:
        df_view = df_view.sort_values(by=sort_col, ascending=True, na_position="last")
    df_view = df_view[[c for c in df_view.columns if not c.startswith("__sort_")]]

    for col_mat in ["Matrícula R.", "Matrícula A."]:
        if col_mat in df_view.columns:
            df_view[col_mat] = df_view[col_mat].fillna("—").astype(str).str.replace(r"\.0$", "", regex=True)

    for col_int in ["CHI", "Clientes", "Dias uteis"]:
        if col_int in df_view.columns:
            df_view[col_int] = pd.to_numeric(df_view[col_int], errors="coerce").fillna(0).round().astype(int)

    if "Peso" in df_view.columns:
        def _clean_peso(v):
            if pd.isna(v) or str(v).strip() == "" or str(v).strip().lower() == "nan":
                return "0"
            try:
                return str(round(float(v)))
            except (ValueError, TypeError):
                return str(v).strip()
        df_view["Peso"] = df_view["Peso"].apply(_clean_peso)

    total_count = len(df_view)
    df_slice = df_view.head(limit).fillna("—")
    columns = list(df_slice.columns)

    rows_out = []
    for _, row in df_slice.iterrows():
        status_conj = str(row.get("Conjunto", "—")).strip()
        status_aut = str(row.get("E-mail", "—")).strip()
        tem_email = status_aut in ("DECP", "Urgência", "DECP + Urgência")
        sit_val = str(row.get("Situação", row.get(col_situacao, ""))).strip().upper() if col_situacao else str(row.get("Situação", "")).strip().upper()

        row_class = ""
        if "REPROVAD" in sit_val or "CANCELAD" in sit_val:
            row_class = "row-muted"
        elif status_conj == "RESTRITO":
            row_class = "row-green" if tem_email else "row-red"
        elif status_conj == "CONFERIR BI!":
            row_class = "row-green" if tem_email else "row-orange"
        elif tem_email:
            row_class = "row-green"
        elif status_aut == "Pendente":
            row_class = "row-red"

        cells = []
        for col in columns:
            c_cls = ""
            if col in ("Conjunto", "Restrito"):
                if status_conj == "RESTRITO" and tem_email:
                    c_cls = "cell-restrito"
                elif status_conj == "CONFERIR BI!" and tem_email:
                    c_cls = "cell-divergente"
            cells.append({"val": row[col], "cls": c_cls})
        rows_out.append({"row_class": row_class, "cells": cells})

    return {"columns": columns, "rows": rows_out, "total_count": total_count}

