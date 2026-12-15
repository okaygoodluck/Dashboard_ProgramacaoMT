import json
import uuid
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def _base_layout(height: int = 320, title: str | None = None, margin: dict | None = None) -> dict:
    return dict(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e2e8f0", size=11),
        height=height,
        title=dict(text=title, font=dict(size=13, color="#f8fafc")) if title else None,
        margin=margin or dict(l=12, r=12, t=36 if title else 18, b=36),
        xaxis=dict(gridcolor="rgba(255,255,255,0.06)", zeroline=False),
        yaxis=dict(gridcolor="rgba(255,255,255,0.08)", zeroline=False),
        hoverlabel=dict(bgcolor="#1e293b", bordercolor="#334155", font=dict(color="#f8fafc", size=12)),
    )


def _to_html(fig: go.Figure, div_id: str | None = None) -> str:
    return fig.to_html(
        full_html=False,
        include_plotlyjs=False,
        div_id=div_id,
        config={"displaylogo": False, "displayModeBar": False, "responsive": True},
    )


def chart_volume_responsavel(df_agg: pd.DataFrame) -> str:
    if df_agg is None or df_agg.empty:
        return "<p class='alert alert-info'>Sem dados de volume.</p>"
    fig = go.Figure(
        go.Bar(
            x=df_agg["Responsavel"],
            y=df_agg["Total"],
            marker_color="#3b82f6",
            text=df_agg["Total"],
            textposition="outside",
        )
    )
    layout = _base_layout(300)
    layout["xaxis"]["type"] = "category"
    layout["xaxis"]["tickangle"] = -40
    layout["yaxis"]["title"] = "Volume"
    fig.update_layout(**layout)
    return _to_html(fig)


def chart_atrasos_responsavel(df_agg: pd.DataFrame) -> str:
    if df_agg is None or df_agg.empty:
        return "<p class='alert alert-info'>Sem dados de atrasos.</p>"
    df_atr = df_agg.sort_values("Atrasadas", ascending=False)
    fig = go.Figure(
        go.Bar(
            x=df_atr["Responsavel"],
            y=df_atr["Atrasadas"],
            marker_color="#ff4b4b",
            text=df_atr["Atrasadas"],
            textposition="outside",
        )
    )
    layout = _base_layout(300)
    layout["xaxis"]["type"] = "category"
    layout["xaxis"]["tickangle"] = -40
    layout["yaxis"]["title"] = "Qtd Atrasos"
    fig.update_layout(**layout)
    return _to_html(fig)


def chart_malha_volume(df_malha_agg: pd.DataFrame, col_malha: str) -> str:
    if df_malha_agg is None or df_malha_agg.empty:
        return "<p class='alert alert-info'>Sem dados de malha.</p>"
    top = df_malha_agg.head(10)
    fig = go.Figure(
        go.Bar(
            x=top[col_malha],
            y=top["Total"],
            marker_color="#60a5fa",
            text=top["Total"],
            textposition="outside",
            customdata=top[["% Atraso"]].values,
            hovertemplate="<b>%{x}</b><br>Volume: %{y}<br>% Atraso: %{customdata[0]}%<extra></extra>",
        )
    )
    layout = _base_layout(310)
    layout["xaxis"]["type"] = "category"
    layout["yaxis"]["title"] = "Volume"
    fig.update_layout(**layout)
    return _to_html(fig)


def chart_malha_atrasos(df_malha_agg: pd.DataFrame, col_malha: str) -> str:
    if df_malha_agg is None or df_malha_agg.empty:
        return "<p class='alert alert-info'>Sem dados de atrasos por malha.</p>"
    top = df_malha_agg.sort_values("Atrasadas", ascending=False).head(10)
    fig = go.Figure(
        go.Bar(
            x=top[col_malha],
            y=top["Atrasadas"],
            marker_color="#ff4b4b",
            text=top["Atrasadas"],
            textposition="outside",
            customdata=top[["Total"]].values,
            hovertemplate="<b>%{x}</b><br>Atrasadas: %{y}<br>Total: %{customdata[0]}<extra></extra>",
        )
    )
    layout = _base_layout(310)
    layout["xaxis"]["type"] = "category"
    layout["yaxis"]["title"] = "Qtd Atrasos"
    fig.update_layout(**layout)
    return _to_html(fig)


def chart_regiao_quantidade(df_ra: pd.DataFrame, col_regiao: str) -> str:
    if df_ra is None or df_ra.empty:
        return "<p class='alert alert-info'>Selecione ao menos uma localidade para exibir o gráfico.</p>"

    df_plot = df_ra.sort_values("Total", ascending=False)
    fig = go.Figure(
        go.Bar(
            x=df_plot[col_regiao],
            y=df_plot["Total"],
            marker_color="#38bdf8",
            text=df_plot["Total"],
            textposition="outside",
            hovertemplate="<b>%{x}</b><br>Quantidade: %{y}<extra></extra>",
        )
    )
    layout = _base_layout(380, margin=dict(l=12, r=12, t=24, b=90))
    layout["xaxis"]["type"] = "category"
    layout["xaxis"]["tickangle"] = -35
    layout["xaxis"]["title"] = "Localidade"
    layout["yaxis"]["title"] = "Quantidade"
    fig.update_layout(**layout)
    return _to_html(fig)


def chart_regiao_atrasos(df_ra: pd.DataFrame, col_regiao: str) -> str:
    if df_ra is None or df_ra.empty:
        return "<p class='alert alert-info'>Selecione ao menos uma localidade para exibir o gráfico.</p>"

    df_plot = df_ra.sort_values("Atrasadas", ascending=False)
    fig = go.Figure(
        go.Bar(
            x=df_plot[col_regiao],
            y=df_plot["Atrasadas"],
            marker_color="#ff4b4b",
            text=df_plot["Atrasadas"],
            textposition="outside",
            customdata=df_plot[["Total"]].values if "Total" in df_plot.columns else None,
            hovertemplate="<b>%{x}</b><br>Atrasadas: %{y}<extra></extra>",
        )
    )
    layout = _base_layout(380, margin=dict(l=12, r=12, t=24, b=90))
    layout["xaxis"]["type"] = "category"
    layout["xaxis"]["tickangle"] = -35
    layout["xaxis"]["title"] = "Localidade"
    layout["yaxis"]["title"] = "Qtd Atrasos"
    fig.update_layout(**layout)
    return _to_html(fig)


def chart_regiao_peso(df_plot: pd.DataFrame, col_regiao: str) -> str:
    if df_plot is None or df_plot.empty:
        return "<p class='alert alert-info'>Selecione ao menos uma região com dados para exibir o gráfico.</p>"

    def _peso_sort_key(v):
        s = str(v).strip()
        return (0, int(s), s) if s.isdigit() else (1, 999999, s)

    pesos_ord = sorted(df_plot["Peso"].astype(str).unique().tolist(), key=_peso_sort_key)
    fig = px.bar(
        df_plot,
        x="Peso",
        y="Quantidade",
        color=col_regiao,
        barmode="group",
        text="Quantidade",
        color_discrete_sequence=px.colors.qualitative.T10,
        template="plotly_dark",
    )
    fig.update_traces(textposition="outside")
    layout = _base_layout(380)
    layout["xaxis"]["type"] = "category"
    layout["xaxis"]["categoryorder"] = "array"
    layout["xaxis"]["categoryarray"] = pesos_ord
    layout["xaxis"]["title"] = "Peso Unitário"
    layout["yaxis"]["title"] = "Qtde Manobras"
    layout["legend"] = dict(title="Região")
    fig.update_layout(**layout)
    return _to_html(fig)


def chart_performance_tecnico(df_perf: pd.DataFrame, resp_d1: str) -> str:
    if df_perf is None or df_perf.empty:
        return f"<p class='alert alert-warn'>Não há dados consolidados para {resp_d1} no período selecionado.</p>"

    df = df_perf.copy()
    for c_req in [
        "Novas", "Tratadas", "Iniciadas", "Enviadas_Condis", "Elaboradas",
        "Elaboradas_Hoje_Ontem", "Elaboradas_Mais_2_Dias", "Reprovadas",
        "Pendentes_Iniciadas_Dia", "Pendentes_Dias_Anteriores",
    ]:
        if c_req not in df.columns:
            if c_req == "Elaboradas_Hoje_Ontem":
                df[c_req] = df.get("Elaboradas", 0)
            elif c_req == "Pendentes_Dias_Anteriores":
                df[c_req] = df.get("Pendentes_Iniciadas", 0)
            else:
                df[c_req] = 0
        df[c_req] = df[c_req].fillna(0).astype(int)

    df["Data_Exibicao"] = pd.to_datetime(df["Data"]).dt.strftime("%d/%m/%Y")
    fig = go.Figure()

    series_defs = [
        ("Aprovadas no dia", "Novas", "#3b82f6"),
        ("Em elaboração (+2 dias)", "Pendentes_Dias_Anteriores", "#ef4444"),
        ("Em elaboração (Hoje e ontem)", "Pendentes_Iniciadas_Dia", "#eab308"),
    ]
    tem_marco = any(df["Data"] >= "2026-10-26")
    if tem_marco:
        df["Condis_Ou_Legado"] = df.apply(
            lambda r: r["Tratadas"] if str(r["Data"]) < "2026-10-26" else r["Enviadas_Condis"],
            axis=1,
        )
        series_defs.extend([
            ("Elaboradas/Em analise (+2 dias)", "Elaboradas_Mais_2_Dias", "#334155"),
            ("Elaboradas/Em analise (Hoje e ontem)", "Elaboradas_Hoje_Ontem", "#9333ea"),
            ("Enviadas ao Condis", "Condis_Ou_Legado", "#10b981"),
            ("Reprovadas/Canceladas", "Reprovadas", "#f97316"),
        ])
    else:
        series_defs.append(("Tratadas/Reprovadas", "Tratadas", "#10b981"))

    for nome_serie, col_name, color in series_defs:
        fig.add_trace(
            go.Bar(
                x=df["Data_Exibicao"],
                y=df[col_name],
                name=nome_serie,
                marker_color=color,
                text=df[col_name],
                textposition="outside",
                customdata=[nome_serie] * len(df),
            )
        )

    layout = _base_layout(360, margin=dict(l=12, r=12, t=42, b=42))
    layout["barmode"] = "group"
    layout["hovermode"] = "x unified"
    layout["xaxis"]["title"] = "Data"
    layout["xaxis"]["type"] = "category"
    layout["yaxis"]["title"] = "Quantidade"
    layout["legend"] = dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0)
    fig.update_layout(**layout)

    div_id = f"perf-tecnico-{uuid.uuid4().hex[:10]}"
    html = _to_html(fig, div_id=div_id)
    resp_js = json.dumps(resp_d1)
    hook_js = f"""
<script>
(function() {{
  function bindPlotClick(tries) {{
    var el = document.getElementById("{div_id}");
    if (el && typeof el.on === "function") {{
      el.on("plotly_click", function(data) {{
        if (!data || !data.points || !data.points.length) return;
        var pt = data.points[0];
        var dt = pt.x;
        var serie = pt.customdata || (pt.data && pt.data.name) || "Aprovadas no dia";
        if (window.htmx) {{
          htmx.ajax("GET", "/partials/relatorios/drilldown?resp=" + encodeURIComponent({resp_js}) + "&data=" + encodeURIComponent(dt) + "&serie=" + encodeURIComponent(serie), {{
            target: "#perf-drilldown",
            swap: "innerHTML"
          }});
        }}
      }});
    }} else if (tries > 0) {{
      setTimeout(function() {{ bindPlotClick(tries - 1); }}, 60);
    }}
  }}
  bindPlotClick(15);
}})();
</script>
"""
    return html + hook_js


def chart_produtividade_media(resumo_prod: dict) -> str:
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=["Aprovadas no dia", "Enviadas ao CONDIS", "Reprovadas/Canceladas"],
            y=[
                resumo_prod.get("media_novas", 0.0),
                resumo_prod["media_condis"],
                resumo_prod.get("media_reprovadas", 0.0),
            ],
            name="Fluxo Médio (/dia útil)",
            marker_color=["#3b82f6", "#10b981", "#f97316"],
            text=[
                f"{resumo_prod.get('media_novas', 0.0):.1f}",
                f"{resumo_prod['media_condis']:.1f}",
                f"{resumo_prod.get('media_reprovadas', 0.0):.1f}",
            ],
            textposition="outside",
        )
    )
    fig.add_trace(
        go.Bar(
            x=["Em Elaboração", "Elaboradas / Em Análise"],
            y=[resumo_prod["media_em_elaboracao"], resumo_prod["media_elaboradas"]],
            name="Estoque Médio Retido (/dia útil)",
            marker_color=["#eab308", "#9333ea"],
            text=[f"{resumo_prod['media_em_elaboracao']:.1f}", f"{resumo_prod['media_elaboradas']:.1f}"],
            textposition="outside",
        )
    )
    max_bar = max([
        resumo_prod.get("media_novas", 0.0),
        resumo_prod["media_condis"],
        resumo_prod.get("media_reprovadas", 0.0),
        resumo_prod["media_em_elaboracao"],
        resumo_prod["media_elaboradas"],
        1.0,
    ])
    layout = _base_layout(320, margin=dict(l=12, r=12, t=24, b=24))
    layout["barmode"] = "stack"
    layout["showlegend"] = False
    layout["xaxis"]["type"] = "category"
    layout["xaxis"]["categoryorder"] = "array"
    layout["xaxis"]["categoryarray"] = [
        "Aprovadas no dia",
        "Enviadas ao CONDIS",
        "Reprovadas/Canceladas",
        "Em Elaboração",
        "Elaboradas / Em Análise",
    ]
    layout["yaxis"]["title"] = "Média de Manobras / Dia Útil"
    layout["yaxis"]["range"] = [0, max_bar * 1.28]
    fig.update_layout(**layout)
    return _to_html(fig)


def chart_fluxo_manobras(df_fluxo: pd.DataFrame, regiao_sel: str, resp_sel: str) -> str:
    if df_fluxo is None or df_fluxo.empty:
        return "<p class='alert alert-info'>Nenhum dado de fluxo encontrado para os filtros selecionados.</p>"

    df = df_fluxo.copy()
    df["Data_Exibicao"] = pd.to_datetime(df["Data"]).dt.strftime("%d/%m/%Y")
    if "Reprovadas" not in df.columns:
        df["Reprovadas"] = 0

    df_melted = df.rename(
        columns={"Tratadas": "Enviadas ao Condis", "Reprovadas": "Reprovadas/Canceladas"}
    ).melt(
        id_vars=["Data_Exibicao"],
        value_vars=["Novas", "Enviadas ao Condis", "Reprovadas/Canceladas"],
        var_name="Tipo",
        value_name="Quantidade",
    )

    fig = px.bar(
        df_melted,
        x="Data_Exibicao",
        y="Quantidade",
        color="Tipo",
        barmode="group",
        text="Quantidade",
        color_discrete_map={
            "Novas": "#3b82f6",
            "Enviadas ao Condis": "#10b981",
            "Reprovadas/Canceladas": "#f97316",
        },
        title=f"Fluxo de Manobras ({regiao_sel} | {resp_sel})",
    )
    fig.update_traces(textposition="outside")
    layout = _base_layout(340, title=f"Fluxo de Manobras ({regiao_sel} | {resp_sel})", margin=dict(l=12, r=12, t=44, b=24))
    layout["xaxis"]["title"] = "Data"
    layout["xaxis"]["type"] = "category"
    layout["yaxis"]["title"] = "Quantidade de Manobras"
    layout["hovermode"] = "x unified"
    layout["legend"] = dict(title="Tipo de Demanda", orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    fig.update_layout(**layout)
    return _to_html(fig)


def chart_rank_elevadas(df_rank_piores: pd.DataFrame, dt_ini_str: str, dt_fim_str: str) -> str:
    if df_rank_piores is None or df_rank_piores.empty:
        return "<p class='alert alert-info'>Nenhuma região com demandas elevadas (saldo positivo) no período selecionado.</p>"

    df = df_rank_piores.copy()
    df["Texto_Barra"] = df["Saldo"].apply(lambda x: f"+{x}")
    fig = px.bar(
        df,
        x="Regiao",
        y="Saldo",
        text="Texto_Barra",
        color="Saldo",
        color_continuous_scale=["#f59e0b", "#ef4444"],
        title=f"Rank das Demandas Elevadas ({dt_ini_str} a {dt_fim_str})",
    )
    fig.update_traces(textposition="outside")
    n_p = len(df)
    if n_p == 1:
        fig.update_traces(width=0.20)
    elif n_p == 2:
        fig.update_traces(width=0.35)
    elif n_p == 3:
        fig.update_traces(width=0.45)
    layout = _base_layout(320, title=f"Rank das Demandas Elevadas ({dt_ini_str} a {dt_fim_str})")
    layout["xaxis"]["title"] = "Região"
    layout["xaxis"]["type"] = "category"
    layout["yaxis"]["title"] = "Saldo (Novas - Enviadas)"
    layout["showlegend"] = False
    layout["coloraxis_showscale"] = False
    fig.update_layout(**layout)
    return _to_html(fig)


def chart_rank_controladas(df_rank_melhores: pd.DataFrame, dt_ini_str: str, dt_fim_str: str) -> str:
    if df_rank_melhores is None or df_rank_melhores.empty:
        return "<p class='alert alert-info'>Nenhuma região com demandas controladas (saldo neutro ou negativo) no período selecionado.</p>"

    df = df_rank_melhores.copy()
    df["Texto_Barra"] = df["Saldo"].astype(str)
    fig = px.bar(
        df,
        x="Regiao",
        y="Saldo",
        text="Texto_Barra",
        color="Saldo",
        color_continuous_scale=["#10b981", "#38bdf8", "#94a3b8"],
        title=f"Rank das Demandas Controladas ({dt_ini_str} a {dt_fim_str})",
    )
    fig.update_traces(textposition="outside")
    n_m = len(df)
    if n_m == 1:
        fig.update_traces(width=0.20)
    elif n_m == 2:
        fig.update_traces(width=0.35)
    elif n_m == 3:
        fig.update_traces(width=0.45)
    layout = _base_layout(320, title=f"Rank das Demandas Controladas ({dt_ini_str} a {dt_fim_str})")
    layout["xaxis"]["title"] = "Região"
    layout["xaxis"]["type"] = "category"
    layout["yaxis"]["title"] = "Saldo (Novas - Enviadas)"
    layout["showlegend"] = False
    layout["coloraxis_showscale"] = False
    fig.update_layout(**layout)
    return _to_html(fig)

