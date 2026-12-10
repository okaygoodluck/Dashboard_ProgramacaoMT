import streamlit as st
import pandas as pd
import sys
import platform
import asyncio

# Patch para evitar warning inofensivo de socket no Windows (ProactorBasePipeTransport connection_lost ao dar F5)
if platform.system() == 'Windows' and sys.version_info >= (3, 8):
    try:
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            # pyright: ignore[reportDeprecated]
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())  # type: ignore
    except Exception:
        pass

import altair as alt
import glob
import os
import numpy as np
from datetime import datetime, date, timedelta
from streamlit_autorefresh import st_autorefresh
import db_manager
import components.vanguard_cards as vanguard_cards
import views.tab_calendario as tab_calendario
import extra_streamlit_components as stx

# --- IMPORTAÇÃO DOS MÓDULOS CCP (Centro de Controle da Programação) ---
from ccp_ui import (
    DESIGN_SYSTEM, 
    inject_ui_assets, 
    inject_ui_css,
    login_screen,
    change_password_screen,
    ICONS
)
from components.vanguard_cards import (
    premium_metric_card, 
    circular_progress_ring
)
from components.vanguard_charts import (
    render_volume_by_responsible,
    render_delays_by_responsible,
    render_volume_by_mesh,
    render_delays_by_mesh,
    render_qty_x_weight_chart
)
from views.tab_detalhes import render_tab_detalhes, renderizar_tabela_detalhada_estilizada
from views.tab_config import render_tab_config
from views.tab_calendario import render_tab_calendario

# Inicializa banco de dados de sessões no startup

# Configuração da página (Deve ser a primeira linha de comando Streamlit)
st.set_page_config(
    page_title="Centro de Controle da Programação",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'Get Help': None,
        'Report a bug': None,
        'About': None
    }
)

# --- CONFIGURAÇÃO DA PÁGINA ---

# 0. Instancia o Gerenciador de Cookies Nativos
cookie_manager = stx.CookieManager()

def safe_delete_cookie(cm, cookie_name):
    """Deleta o cookie defensivamente, evitando KeyError quando já foi removido pelo componente."""
    if not cm:
        return
    try:
        if hasattr(cm, 'cookies') and isinstance(cm.cookies, dict):
            if cookie_name in cm.cookies:
                cm.delete(cookie_name)
        else:
            cm.delete(cookie_name)
    except (KeyError, Exception):
        pass

# --- SISTEMA DE AUTENTICAÇÃO E PERSISTÊNCIA CCP ---
if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False

if st.session_state.get('force_logout'):
    safe_delete_cookie(cookie_manager, "control_token")
    st.session_state.pop('force_logout', None)

# Limpeza de URL segura após renderização do cookie
if st.session_state.get('clear_token_soon'):
    st.query_params.clear()
    st.session_state['clear_token_soon'] = False

# 1. Tenta reconectar se não estiver logado
if not st.session_state.logged_in:
    # Ordem de prioridade: Session State (Novo Login) -> Cookie Manager -> Query Param
    token_auth = st.session_state.get('login_token_ready') or cookie_manager.get("control_token") or st.query_params.get("ctoken")
    
    if token_auth:
        user_data = db_manager.validar_token_sessao(token_auth)
        if user_data:
            st.session_state.logged_in = True
            st.session_state.user_matricula = user_data[0]
            st.session_state.user_nome = user_data[1]
            st.session_state.user_nivel = user_data[2]
            st.session_state.senha_provisoria = bool(user_data[3])
            
            # Se o token for novo (veio da tela de login ou da URL), assamos ele no Cookie Manager
            if st.session_state.get('login_token_ready') or st.query_params.get("ctoken"):
                cookie_manager.set("control_token", token_auth, max_age=2592000)
                # Marcar para limpar a URL e o state no próximo clique, garantindo que o cookie tenha tempo de renderizar
                st.session_state['clear_token_soon'] = True
                
                if 'login_token_ready' in st.session_state:
                    st.session_state.pop('login_token_ready')
        else:
            # Token inválido: limpa rastros
            safe_delete_cookie(cookie_manager, "control_token")
            if st.query_params.get("ctoken"):
                st.query_params.clear()
            if 'login_token_ready' in st.session_state:
                st.session_state.pop('login_token_ready')

# 2. Bloqueio de Acesso Global
if not st.session_state.logged_in:
    login_screen(cookie_manager)
    st.stop()

# 3. Verificação de Senha Provisória
if st.session_state.get('senha_provisoria'):
    change_password_screen()
    st.stop()



# --- CONFIGURAÇÃO DE TEMA ---
# O tema agora é gerenciado nativamente pelo menu do Streamlit (Settings > Theme)
# para garantir que as tabelas mudem de cor corretamente.

# --- INJEÇÃO DE ESTILOS E ASSETS ---
inject_ui_css()
inject_ui_assets()




# --- CONFIGURAÇÃO DE FERIADOS (Sincronizado com Calendário HTML) ---
FERIADOS_BASE = [
    # 2024
    '2024-01-01', '2024-02-12', '2024-02-13', '2024-03-29', '2024-04-21', 
    '2024-05-01', '2024-05-30', '2024-09-07', '2024-10-12', '2024-11-02', 
    '2024-11-15', '2024-11-20', '2024-12-25',
    # 2025
    '2025-01-01', '2025-03-03', '2025-03-04', '2025-03-05', '2025-04-18', 
    '2025-04-21', '2025-05-01', '2025-05-02', '2025-06-19', '2025-06-20', 
    '2025-08-15', '2025-09-07', '2025-10-12', '2025-11-02', '2025-11-15', 
    '2025-11-20', '2025-11-21', '2025-12-24', '2025-12-25', '2025-12-26', 
    '2025-12-31',
    # 2026
    '2026-01-01', '2026-01-02', '2026-02-16', '2026-02-17', '2026-02-18',
    '2026-04-03', '2026-04-20', '2026-04-21', '2026-05-01', '2026-06-04', 
    '2026-08-15', '2026-09-07', '2026-10-12', '2026-11-02', '2026-11-15',
    '2026-11-20', '2026-12-07', '2026-12-08', '2026-12-25', '2026-12-31',
    '2027-01-01', '2027-02-08', '2027-02-09', '2027-02-10', '2027-03-26',
    '2027-04-21', '2027-05-01', '2027-05-27', '2027-08-15', '2027-09-07',
    '2027-10-12', '2027-11-02', '2027-11-15', '2027-11-20', '2027-12-08',
    '2027-12-25', '2027-12-31'
]

# Função para calcular dias úteis RESTANTES (Data Inicio - Hoje)
def calcular_dias_uteis_restantes(data_inicio):
    if pd.isnull(data_inicio):
        return None
    
    # Extrai o objeto date nativo com validação rigorosa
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

    # Usa a lista global consolidada
    feriados = FERIADOS_BASE

    # ---------------------------------------------------------
    # CORREÇÃO: Força a conversão para Data nativa do Numpy. Isso 
    # evita que a função falhe ocultamente e marque tudo como "Atrasada".
    # ---------------------------------------------------------
    feriados_np = np.array(feriados, dtype='datetime64[D]')
    
    try:
        # Congelamento do "Relógio de Hoje"
        hoje_util = np.busday_offset(hoje_date, 0, roll='backward', weekmask='1111100', holidays=feriados_np)
        
        # Congelamento da "Data de Início" da Solicitação
        data_inicio_util = np.busday_offset(dt_inicio, 0, roll='backward', weekmask='1111100', holidays=feriados_np)
        
        return int(np.busday_count(hoje_util, data_inicio_util, weekmask='1111100', holidays=feriados_np))
    except Exception as e:
        print(f"Erro no cálculo de dias úteis: {e}")
        return None

# Função para calcular status de atraso
def verificar_status_atraso(row):
    # Situações que indicam conclusão ou cancelamento (ignora atraso)
    situacao = str(row.get('Situação', '')).upper()
    is_aprovada = "APROVADA" in situacao or "APROVADO" in situacao
    is_elaboracao = "ELABORAÇÃO" in situacao or "ELABORACAO" in situacao
    
    # Apenas solicitações ativas da programação (Aprovadas ou Em Elaboração) participam da esteira de prazos
    if not is_aprovada and not is_elaboracao:
        return "Concluída/Outros"
    
    dias_restantes = row.get('Dias_Uteis_Restantes')
    
    if pd.isna(dias_restantes):
        return "Sem Data"
        
    urgencia = str(row.get('Urgência', '')).upper()
    
    # Se a data já passou (negativo), é Atrasada
    if dias_restantes < 0:
        return "Atrasada"

    # REGRA: PRAZO PADRÃO (8 DIAS ÚTEIS DE ANTECEDÊNCIA - CONFORME CALENDÁRIO "AVISOS")
    limite_prazo = 8

    # REGRA 1: URGÊNCIA / FORA DO PRAZO DA CAIXA (Prioridade Alta)
    # Contempla tanto solicitações Aprovadas quanto Em Elaboração para o Card "Foras do Prazo (Caixa)"
    if 'SIM' in urgencia or urgencia.strip() in ['S', 'TRUE', '1']:
        return "Urgência"

    # REGRA 2: PRAZO NORMAL (X DIAS DE ANTECEDÊNCIA)
    # Se dias > limite: No Prazo (Tem antecedência suficiente)
    if dias_restantes > limite_prazo:
        return "No Prazo"
    
    # Se dias == limite: Alerta de Prazo (Apenas Aprovadas entram no card de aviso de 8 dias)
    if dias_restantes == limite_prazo:
        return "Alerta de Prazo" if is_aprovada else "No Prazo"

    # Se dias < limite: Atrasada (Não cumpriu antecedência mínima, contemplando Aprovadas e Em Elaboração)
    return "Atrasada"


def tratar_snapshot_diario(total, atrasadas, alertas, urgencias, no_prazo):
    """Verifica se já existe snapshot hoje e salva se necessário."""
    # Se chegarmos aqui sem dados, ignora
    if total == 0:
        return
        
    df_hist = db_manager.get_historico_kpis(dias=1)
    hoje = date.today().isoformat()
    
    # Se o banco estiver vazio ou o último registro não for hoje
    needs_update = True
    if not df_hist.empty:
        if df_hist.iloc[0]['data_ref'] == hoje:
            needs_update = False
            
    if needs_update and db_manager.is_server_mode():
        kpis = {
            'total': total,
            'atrasadas': atrasadas,
            'alertas': alertas,
            'urgencias': urgencias,
            'no_prazo': no_prazo
        }
        db_manager.salvar_kpi_diario(kpis)



# Função para carregar o arquivo mais recente (AGORA VIA BANCO DE DADOS)
@st.cache_data(ttl=60)  # Cache de 1 minuto para não reler banco toda hora
def load_latest_data():
    arquivo_mais_recente = None
    # 1. Tenta carregar do Banco de Dados
    df = db_manager.carregar_dados_recentes()
    
    if df is not None and not df.empty:
        pass
    else:
        # 2. Fallback: Procura arquivos Excel se o banco estiver vazio (primeira execução)
        pasta_relatorios = "relatorios"
        if os.path.exists(pasta_relatorios):
            arquivos = glob.glob(os.path.join(pasta_relatorios, "relatorio_demanda_*.xlsx"))
        else:
            arquivos = []

        if not arquivos:
            arquivos = glob.glob("relatorio_demanda_*.xlsx")
        
        if arquivos:
            arquivo_mais_recente = max(arquivos, key=os.path.getctime)
            try:
                df = pd.read_excel(arquivo_mais_recente)
            except Exception:
                return None, None, None, None, None, None, None
        else:
            return None, None, None, None, None, None, None

    # PROCESSAMENTO DE DATAS E STATUS
    try:
        # Tenta achar coluna de Data de Início
        col_data = next((c for c in df.columns if 'início' in c.lower() or 'inicio' in c.lower()), None)
        
        if col_data:
            # Converte coluna para datetime
            df[col_data] = pd.to_datetime(df[col_data], dayfirst=True, errors='coerce')
            
            # Calcula dias úteis RESTANTES para cada linha
            df['Dias_Uteis_Restantes'] = df[col_data].apply(calcular_dias_uteis_restantes)
            
            cols = df.columns.tolist()
            col_malha = 'Ref_Malha' if 'Ref_Malha' in cols else ('Malha' if 'Malha' in cols else cols[0])
            col_regiao = 'Ref_Regiao' if 'Ref_Regiao' in cols else ('Região' if 'Região' in cols else cols[1])
            col_situacao = next((c for c in cols if 'situa' in c.lower()), None)
            col_urgencia = next((c for c in cols if 'urg' in c.lower()), None)
            col_finalidade = next((c for c in cols if 'finalidade' in c.lower()), None)
            
            # Sanitização contra nulos em colunas categóricas
            if col_malha in df.columns:
                df[col_malha] = df[col_malha].fillna('Não Definida').astype(str)
            if col_regiao in df.columns:
                df[col_regiao] = df[col_regiao].fillna('Não Definida').astype(str)
            if 'Responsavel' in df.columns:
                df['Responsavel'] = df['Responsavel'].fillna('Não Atribuído').astype(str)
            
            # Garante que colunas essenciais existam com os nomes esperados para a função
            if col_finalidade:
                df['Finalidade'] = df[col_finalidade]
            else:
                df['Finalidade'] = ''
                
            if col_situacao:
                df['Situação'] = df[col_situacao]
            else:
                df['Situação'] = ''
                
            if col_urgencia:
                df['Urgência'] = df[col_urgencia]
            else:
                df['Urgência'] = ''

            # Aplica regra de status
            df['Status_Prazo'] = df.apply(verificar_status_atraso, axis=1)
            
            # Tenta obter a data de extração
            data_extracao = None
            if 'Data_Extracao' in df.columns:
                # Se veio do banco, pega da primeira linha (assume que todas são iguais do snapshot)
                try:
                    data_extracao = pd.to_datetime(df['Data_Extracao'].iloc[0])
                except Exception:
                    data_extracao = datetime.now()
            elif arquivo_mais_recente and os.path.exists(arquivo_mais_recente):
                # Se veio do Excel
                try:
                    timestamp = os.path.getmtime(arquivo_mais_recente)
                    data_extracao = datetime.fromtimestamp(timestamp)
                except Exception:
                    data_extracao = datetime.now()
            else:
                 # Fallback
                 data_extracao = datetime.now()

            # --- INTEGRAÇÃO MESÃO DIÁRIO ---
            try:
                try:
                    from dotenv import load_dotenv
                    load_dotenv()
                except ImportError:
                    pass
                hoje = datetime.now()
                pasta_mesao = os.environ.get("CCP_MESAO_DIARIO_PATH")
                if not pasta_mesao or not os.path.exists(pasta_mesao):
                    _cands_mesao = [
                        r"\\SACORPARQ1.cemig.ad.corp\GROUPS\IT\ODCO\PROGRAMACAO_MT\Mesao_Diario",
                        r"\\SACORPARQ1\GROUPS\IT\ODCO\PROGRAMACAO_MT\Mesao_Diario",
                        r"I:\IT\ODCO\PROGRAMACAO_MT\Mesao_Diario"
                    ]
                    pasta_mesao = next((p for p in _cands_mesao if os.path.exists(p)), _cands_mesao[0])
                data_str_hj = hoje.strftime("%d_%m_%y")
                arquivo_mesao_hj = os.path.join(pasta_mesao, f"Mesao_{data_str_hj}.xlsx")
                
                arquivo_alvo = None
                if os.path.exists(arquivo_mesao_hj):
                    arquivo_alvo = arquivo_mesao_hj
                else:
                    arquivos_mesao = glob.glob(os.path.join(pasta_mesao, "Mesao_*.xlsx"))
                    if arquivos_mesao:
                        arquivo_alvo = max(arquivos_mesao, key=os.path.getmtime)
                
                if arquivo_alvo:
                    df_mesao = pd.read_excel(arquivo_alvo)
                    
                    if 'Solicit' in str(df_mesao.columns.tolist()): 
                        # Identifica as colunas de união dinamicamente (devido a encoding/acentos)
                        # No Mesão, evita-se pegar a coluna "Status Solicitação" para o merge
                        col_sol_db = next((c for c in df.columns if 'Solicit' in c and 'Status' not in c), df.columns[0])
                        col_sol_ms = next((c for c in df_mesao.columns if 'Solicit' in c and 'Status' not in c), df_mesao.columns[0])
                        
                        if col_sol_ms in df_mesao.columns and col_sol_db in df.columns:
                            # Limpa os dados pra evitar erros no merge
                            df['Solicitação_Merge'] = df[col_sol_db].astype(str).str.strip().str.lstrip('0')
                            df_mesao['Solicitação_Merge'] = df_mesao[col_sol_ms].astype(str).str.strip().str.lstrip('0')
                            
                            colunas_mesao = ['Solicitação_Merge']
                            if 'Peso' in df_mesao.columns: colunas_mesao.append('Peso')
                            if 'Clientes' in df_mesao.columns: colunas_mesao.append('Clientes')
                            elif 'Cliente' in df_mesao.columns:
                                df_mesao.rename(columns={'Cliente': 'Clientes'}, inplace=True)
                                colunas_mesao.append('Clientes')
                                
                            if 'CHI' in df_mesao.columns: colunas_mesao.append('CHI')
                            if 'PLE' in df_mesao.columns: colunas_mesao.append('PLE')
                            
                            # Padroniza variações de 'OBRA GD'
                            for var_gd in ['Obra GD', 'OBRA GD', 'OBRA_GD', 'GD']:
                                if var_gd in df_mesao.columns:
                                    df_mesao.rename(columns={var_gd: 'OBRA GD'}, inplace=True)
                                    colunas_mesao.append('OBRA GD')
                                    break
                            
                            col_status_ms = next((c for c in df_mesao.columns if 'status' in c.lower() and 'solic' in c.lower()), None)
                            if col_status_ms:
                                df_mesao['_status_ms_clean'] = df_mesao[col_status_ms].astype(str).str.strip().str.upper()
                                colunas_mesao.append('_status_ms_clean')
                                
                            df_mesao_sub = df_mesao[colunas_mesao].drop_duplicates(subset=['Solicitação_Merge'])
                            df = pd.merge(df, df_mesao_sub, on='Solicitação_Merge', how='left')
                            df.drop(columns=['Solicitação_Merge'], inplace=True)
                            
                            # Reconciliação do status operacional com o Mesão Diário (ex: REPROVADA / CANCELADA)
                            if '_status_ms_clean' in df.columns:
                                mask_reprov_ms = df['_status_ms_clean'].str.contains('REPROVAD|CANCELAD', na=False)
                                if mask_reprov_ms.any():
                                    target_col_sit = col_situacao if (col_situacao and col_situacao in df.columns) else next((c for c in df.columns if 'situa' in c.lower()), None)
                                    if target_col_sit:
                                        df.loc[mask_reprov_ms, target_col_sit] = df.loc[mask_reprov_ms, '_status_ms_clean']
                                df.drop(columns=['_status_ms_clean'], inplace=True)
                            
                            # Reconciliação para evitar colunas duplicadas _x e _y geradas pelo merge
                            for base_c in ['CHI', 'Peso', 'Clientes', 'OBRA GD', 'PLE']:
                                col_x, col_y = f"{base_c}_x", f"{base_c}_y"
                                if col_y in df.columns and col_x in df.columns:
                                    # Dados do Mesão (_y) têm precedência, preenchendo com os do banco (_x) se ausentes
                                    df[base_c] = df[col_y].combine_first(df[col_x])
                                    df.drop(columns=[col_x, col_y], inplace=True)
                                elif col_x in df.columns and base_c not in df.columns:
                                    df.rename(columns={col_x: base_c}, inplace=True)
                                elif col_y in df.columns and base_c not in df.columns:
                                    df.rename(columns={col_y: base_c}, inplace=True)
                        
                        # Preenche valores Vazios com 0 nas colunas numéricas / vazio para texto
                        if 'Peso' in df.columns:
                            # Garante a formatação inicial numérica para tratamento de vazios
                            peso_num = pd.to_numeric(df['Peso'], errors='coerce').fillna(0)
                            df['Peso'] = peso_num.astype(int).astype(str)
                            
                            if 'PLE' in df.columns:
                                mask_ple_preenchido = df['PLE'].notna() & (df['PLE'].astype(str).str.strip() != '') & (df['PLE'].astype(str).str.strip().str.upper() != 'NAN')
                                mask_peso_vazio = df['Peso'] == '0'
                                df.loc[mask_peso_vazio & mask_ple_preenchido, 'Peso'] = df.loc[mask_peso_vazio & mask_ple_preenchido, 'PLE'].astype(str).str.strip()
                                df.drop(columns=['PLE'], inplace=True)
                                
                        if 'Clientes' in df.columns: df['Clientes'] = pd.to_numeric(df['Clientes'], errors='coerce').fillna(0).round().astype(int)
                        if 'CHI' in df.columns: df['CHI'] = pd.to_numeric(df['CHI'], errors='coerce').fillna(0).round().astype(int)
                        if 'OBRA GD' in df.columns: df['OBRA GD'] = df['OBRA GD'].fillna('')
            except Exception as e:
                st.warning(f"Erro ao carregar Mesão Diário: {e}")
            # --------------------------------

            # Reconciliação defensiva final para garantir que nenhuma coluna fique com _x ou _y
            for base_c in ['CHI', 'Peso', 'Clientes', 'OBRA GD', 'PLE']:
                col_x, col_y = f"{base_c}_x", f"{base_c}_y"
                if col_y in df.columns and col_x in df.columns:
                    df[base_c] = df[col_y].combine_first(df[col_x])
                    df.drop(columns=[col_x, col_y], inplace=True)
                elif col_x in df.columns and base_c not in df.columns:
                    df.rename(columns={col_x: base_c}, inplace=True)
                elif col_y in df.columns and base_c not in df.columns:
                    df.rename(columns={col_y: base_c}, inplace=True)

            if 'CHI' in df.columns:
                df['CHI'] = pd.to_numeric(df['CHI'], errors='coerce').fillna(0).round().astype(int)
            if 'Clientes' in df.columns:
                df['Clientes'] = pd.to_numeric(df['Clientes'], errors='coerce').fillna(0).round().astype(int)

            # Guarda para coluna de e-mail da Gestão DECP
            if 'Tem_Email_DECP' not in df.columns:
                df['Tem_Email_DECP'] = False
            else:
                df['Tem_Email_DECP'] = df['Tem_Email_DECP'].fillna(False).astype(bool)

            # Aplica sobreposição de sincronia manual da sessão se existir
            if 'map_email_decp' in st.session_state and isinstance(st.session_state.map_email_decp, dict):
                col_sol_check = next((c for c in df.columns if 'solicita' in c.lower() and 'status' not in c.lower()), None)
                if col_sol_check:
                    for sol_k, has_em in st.session_state.map_email_decp.items():
                        df.loc[df[col_sol_check].astype(str) == str(sol_k), 'Tem_Email_DECP'] = bool(has_em)

            # Guarda para coluna de e-mail de Urgência (Fora do Prazo)
            if 'Tem_Email' not in df.columns:
                df['Tem_Email'] = False
            else:
                df['Tem_Email'] = df['Tem_Email'].fillna(False).astype(bool)

            # Aplica sobreposição de sincronia manual da sessão se existir para Urgência
            if 'map_email_urgencia' in st.session_state and isinstance(st.session_state.map_email_urgencia, dict):
                col_sol_check = next((c for c in df.columns if 'solicita' in c.lower() and 'status' not in c.lower()), None)
                if col_sol_check:
                    for sol_k, has_em in st.session_state.map_email_urgencia.items():
                        df.loc[df[col_sol_check].astype(str) == str(sol_k), 'Tem_Email'] = bool(has_em)

            return df, col_malha, col_regiao, col_situacao, col_urgencia, col_data, data_extracao
        else:
            return None, None, None, None, None, None, None
    except Exception as e:
        st.error(f"Erro ao processar dados: {e}")
        return None, None, None, None, None, None, None

# --- CARREGAMENTO DOS DADOS ---
df, col_malha, col_regiao, col_situacao, col_urgencia, col_data, data_extracao = load_latest_data()

if df is not None:
    # Prepara colunas Em Elaboração e Aprovadas para as contagens nas tabelas
    if col_situacao and col_situacao in df.columns:
        df['Is_Elaboracao'] = df[col_situacao].astype(str).str.upper().str.contains('ELABORAÇÃO|ELABORACAO')
        df['Is_Aprovada'] = df[col_situacao].astype(str).str.upper().str.contains('APROVADA|APROVADO')
    else:
        df['Is_Elaboracao'] = False
        df['Is_Aprovada'] = False

    # --- MAPEAMENTO GLOBAL DO RESPONSÁVEL (Real-time via Banco + Travas) ---
    df['temp_sigla'] = df[col_regiao].astype(str).str.strip().str[:2].str.upper()
    df_map = db_manager.get_mapeamento_regioes()
    
    # 1. Mapeamento por Região (Padrão)
    if not df_map.empty:
        df = df.merge(df_map[['sigla_regiao', 'responsavel', 'matricula']], left_on='temp_sigla', right_on='sigla_regiao', how='left')
        df['Responsavel_Regiao'] = df['responsavel'].fillna("Não Atribuído")
        df['Matricula_Regiao'] = df['matricula']
        df = df.drop(columns=['temp_sigla', 'sigla_regiao', 'responsavel', 'matricula'])
    else:
        df['Responsavel_Regiao'] = "Não Atribuído"
        df['Matricula_Regiao'] = None
        df = df.drop(columns=['temp_sigla'])

    col_sol = next((c for c in df.columns if 'Solicit' in c and 'Status' not in c), df.columns[0])

    # 2. Mapeamento de Resp. Manobra do GDIS-PM (Técnico que assumiu no sistema Cemig)
    col_resp_manobra = next((c for c in df.columns if 'resp' in c.lower() and 'manobra' in c.lower()), None)
    mapa_mat_nome = db_manager.get_mapa_matricula_nome()
    
    def extrair_manobra_info(val):
        if pd.isna(val):
            return None, None
        v_clean = db_manager.normalizar_matricula(str(val).strip())
        if v_clean and v_clean != '-' and len(v_clean) >= 4 and not v_clean.upper().startswith('NÃO') and v_clean.lower() not in db_manager.MATRICULAS_AVISO:
            nome_encontrado = mapa_mat_nome.get(v_clean.lower())
            if nome_encontrado:
                return v_clean, nome_encontrado
        return None, None

    if col_resp_manobra and not df.empty:
        manobra_tuples = df[col_resp_manobra].apply(extrair_manobra_info)
        df['Matricula_Manobra'] = [t[0] for t in manobra_tuples]
        df['Responsavel_Manobra'] = [t[1] for t in manobra_tuples]
    else:
        df['Matricula_Manobra'] = None
        df['Responsavel_Manobra'] = None

    # 3. Verifica se há travas no banco para solicitações em elaboração (Prioridade 1: Resp. Manobra do GDIS-PM, 2: Trava prévia, 3: Responsavel_Regiao)
    df_travadas = db_manager.get_solicitacoes_travadas()
    if not df_travadas.empty:
        df['Solicitacao_str'] = df[col_sol].astype(str).str.strip()
        df = df.merge(df_travadas, left_on='Solicitacao_str', right_on='solicitacao', how='left')
        
        # Hierarquia: 1) Resp. Manobra (GDIS-PM) tem precedência absoluta, 2) Trava prévia no banco, 3) Responsavel_Regiao
        df['Responsavel'] = df['Responsavel_Manobra'].combine_first(df['responsavel_travado']).fillna(df['Responsavel_Regiao'])
        df['Matricula'] = df['Matricula_Manobra'].combine_first(df['matricula_travada']).fillna(df['Matricula_Regiao'])
        
        df = df.drop(columns=['Solicitacao_str', 'solicitacao', 'responsavel_travado', 'matricula_travada'])
    else:
        df['Responsavel'] = df['Responsavel_Manobra'].fillna(df['Responsavel_Regiao'])
        df['Matricula'] = df['Matricula_Manobra'].fillna(df['Matricula_Regiao'])

    df.drop(columns=['Matricula_Manobra', 'Responsavel_Manobra'], inplace=True, errors='ignore')

    # 4. Grava novas travas ou atualiza travas quando assumidas por novo técnico em modo servidor
    if db_manager.is_server_mode():
        solicitacoes_ja_travadas = df_travadas['solicitacao'].tolist() if not df_travadas.empty else []
        para_travar = df[(df['Is_Elaboracao'] == True) & (df['Matricula'].notna())]
        
        if not para_travar.empty:
            db_manager.travar_solicitacoes(para_travar[[col_sol, 'Matricula']].rename(columns={col_sol: 'Solicitação'}))

        # 4.5 Remove travas antigas de solicitações que já não estão mais "Em elaboração"
        solicitacoes_hoje_em_elaboracao = df[df['Is_Elaboracao'] == True][col_sol].astype(str).str.strip().tolist()
        travas_para_remover = [s for s in solicitacoes_ja_travadas if s not in solicitacoes_hoje_em_elaboracao]
        
        if travas_para_remover:
            db_manager.destravar_solicitacoes(travas_para_remover)

        # 5. Atualiza o snapshot de pendentes do dia com os dados atuais mapeados
        db_manager.registrar_snapshot_pendentes(df)

    # --- DEFINIÇÃO DE ESCOPO DE KPIs (Regra de Acesso) ---
    escopo_nivel = getattr(st.session_state, "user_nivel", "ADM")
    escopo_nome = getattr(st.session_state, "user_nome", "")
    if escopo_nivel == "Usuario":
        # Usuário comum vê apenas seus próprios dados no topo
        df_top = df[df['Responsavel'] == escopo_nome] if 'Responsavel' in df.columns else df
        prefix_kpi = "Minha "
    else:
        # Gerencial, SubGerencial e ADM veem o panorama geral
        df_top = df
        prefix_kpi = "Geral: " if escopo_nivel in ["SubGerencial", "Gerencial", "ADM"] else ""

    # 1. KPIs GERAIS (Recálculo Dinâmico ocorrerá após os filtros)
    # Definimos variáveis iniciais caso o processamento falhe
    total_solicitacoes = 0
    qtd_atrasadas = 0
    qtd_urgencia = 0
    qtd_alerta = 0

    # --- 2. FILTROS (No Sidebar - Redesign UI/UX Pro Max) ---
    # Sincroniza preset de data selecionado pelos botões de atalho no sidebar
    if "date_period_preset" in st.session_state:
        st.session_state["v_filter_date"] = st.session_state.pop("date_period_preset")

    def set_date_preset(start_d, end_d):
        st.session_state["date_period_preset"] = (start_d, end_d)

    if st.session_state.get("dados_recarregados_toast"):
        st.session_state.pop("dados_recarregados_toast")
        st.toast("Dados recarregados da rede com sucesso!", icon="🔄")

    # 1. CARD DE PERFIL DO USUÁRIO NO TOPO DO SIDEBAR
    user_nome = getattr(st.session_state, "user_nome", "")
    if not user_nome or not str(user_nome).strip():
        user_nome = "Usuário"
    user_nivel = getattr(st.session_state, "user_nivel", "")
    if not user_nivel or not str(user_nivel).strip():
        user_nivel = "Usuario"
    
    partes_nome = user_nome.split()
    if partes_nome:
        iniciais = (partes_nome[0][0] + (partes_nome[-1][0] if len(partes_nome) > 1 else "")).upper()
    else:
        iniciais = "US"
    
    if user_nivel == "ADM":
        badge_style = "background: linear-gradient(135deg, #f59e0b, #d97706); color: #fff;"
        badge_label = "👑 ADM"
    elif user_nivel == "Gerencial":
        badge_style = "background: linear-gradient(135deg, #3b82f6, #1d4ed8); color: #fff;"
        badge_label = "📊 GERENCIAL"
    elif user_nivel == "SubGerencial":
        badge_style = "background: linear-gradient(135deg, #0284c7, #0369a1); color: #fff;"
        badge_label = "⚡ SUBGERENCIAL"
    else:
        badge_style = "background: linear-gradient(135deg, #10b981, #047857); color: #fff;"
        badge_label = "👤 OPERACIONAL"

    # Oculta o menu lateral globalmente (Opção 3: filtros contextuais sem sidebar)
    st.markdown("""
        <style>
        section[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] {
            display: none !important;
        }
        header[data-testid="stHeader"] {
            height: 0px !important;
            min-height: 0px !important;
            background: transparent !important;
        }
        .block-container, [data-testid="stMainBlockContainer"] {
            padding-top: 0.75rem !important;
        }
        /* Padroniza botões de atalho de período (altura fixa e sem quebra de linha) */
        div[data-testid="stVerticalBlockBorderWrapper"] div[data-testid="stButton"] button {
            white-space: nowrap !important;
            padding: 2px 6px !important;
            font-size: 0.74rem !important;
            font-weight: 600 !important;
            height: 34px !important;
            min-height: 34px !important;
            line-height: 1 !important;
        }
        </style>
    """, unsafe_allow_html=True)

    # STATUS DA CONEXÃO COM O BANCO DE DADOS
    db_status = db_manager.get_db_status()
    if db_status.get("is_network"):
        status_bg = "background: rgba(16, 185, 129, 0.10); border: 1px solid rgba(16, 185, 129, 0.30);"
        status_dot = "#10b981"
        status_title = "REDE CORPORATIVA"
        status_desc = "Base conectada e sincronizada"
    else:
        status_bg = "background: rgba(245, 158, 11, 0.12); border: 1px solid rgba(245, 158, 11, 0.35);"
        status_dot = "#f59e0b"
        status_title = "MODO LOCAL (OFFLINE)"
        status_desc = "Rede inacessível. Conecte-se à VPN Cemig."

    # Prepara datas e opções antes de renderizar o cabeçalho em 2 colunas
    col_filtro_data = next((c for c in df.columns if 'inicio' in c.lower() or 'início' in c.lower()), col_data)
    if col_filtro_data != col_data:
         df[col_filtro_data] = pd.to_datetime(df[col_filtro_data], dayfirst=True, errors='coerce')

    min_date = df[col_filtro_data].min()
    max_date = df[col_filtro_data].max()
    min_date = min_date.date() if not pd.isna(min_date) else datetime.now().date()
    max_date = max_date.date() if not pd.isna(max_date) else datetime.now().date()
    if min_date > max_date: min_date = max_date

    # Data Padrão: Hoje até Hoje + 11 dias úteis
    hoje_date = pd.Timestamp.now().normalize().date()
    feriados_np_filtro = np.array(FERIADOS_BASE, dtype='datetime64[D]')

    def ajustar_fim_periodo(d_end):
        """Se o dia final for seguido de final de semana ou feriado, estende o período até a véspera do próximo dia útil."""
        try:
            prox_du = pd.to_datetime(
                np.busday_offset(d_end, 1, roll='forward', weekmask='1111100', holidays=feriados_np_filtro)
            ).date()
            return prox_du - timedelta(days=1)
        except Exception:
            return d_end

    try:
        decimo_primeiro_dia_util = np.busday_offset(hoje_date, 11, roll='forward', weekmask='1111100', holidays=feriados_np_filtro)
        default_max = ajustar_fim_periodo(pd.to_datetime(decimo_primeiro_dia_util).date())
    except Exception: 
        default_max = hoje_date + timedelta(days=15)
        
    min_value_picker = min(min_date, hoje_date)
    max_value_picker = max(max_date, default_max)
    
    # Se o sinal de Reset Global foi acionado
    if "reset_all_signal" in st.session_state:
        st.session_state.pop("reset_all_signal")
        st.session_state["v_filter_date"] = (hoje_date, default_max)
        for k_rst in ["v_filter_resp", "v_filter_resp_sel", "v_filter_malha", "v_filter_regiao", "v_filter_regiao_sel"]:
            if k_rst in st.session_state:
                st.session_state.pop(k_rst)

    try:
        get_du_date = lambda offset: ajustar_fim_periodo(
            pd.to_datetime(
                np.busday_offset(hoje_date, offset, roll='forward', weekmask='1111100', holidays=feriados_np_filtro)
            ).date()
        )
        date_du8 = get_du_date(8)
        date_du9 = get_du_date(9)
        date_du10 = get_du_date(10)
        date_du11 = get_du_date(11)
    except Exception:
        date_du8 = ajustar_fim_periodo(hoje_date + timedelta(days=10))
        date_du9 = ajustar_fim_periodo(hoje_date + timedelta(days=11))
        date_du10 = ajustar_fim_periodo(hoje_date + timedelta(days=12))
        date_du11 = ajustar_fim_periodo(hoje_date + timedelta(days=13))

    def safe_sorted_unique(series):
        if series is None:
            return []
        vals = [str(x).strip() for x in series.dropna().unique() if str(x).strip() and str(x).strip().lower() != 'nan']
        return sorted(list(set(vals)))

    def trigger_refresh_data():
        st.cache_data.clear()
        st.session_state["dados_recarregados_toast"] = True
        st.rerun()

    def trigger_reset_all():
        st.session_state["reset_all_signal"] = True

    aba_atual_ctx = st.session_state.get("active_tab_nav", "📅 Calendário")
    exibir_filtros_globais = aba_atual_ctx not in ["📊 Relatórios", "⚙️ Configurações"]

    lista_responsaveis = safe_sorted_unique(df_top['Responsavel'])
    filtro_responsaveis_all = safe_sorted_unique(df['Responsavel'])
    lista_regioes_total = safe_sorted_unique(df_top[col_regiao])

    # Título do programa + Atualizar Dados + Última Atualização + Relógio no topo absoluto
    col_hdr_left, col_hdr_right = st.columns([6.6, 3.4], vertical_alignment="center")

    with col_hdr_left:
        st.markdown("""
            <h1 style="margin: 0 0 6px 0; font-size: clamp(1.2rem, 1.8vw, 1.95rem); color: var(--accent-color); line-height: 1.15; word-break: normal;">
                CENTRO DE CONTROLE DA PROGRAMAÇÃO
            </h1>
        """, unsafe_allow_html=True)

    with col_hdr_right:
        st.markdown('<span id="header-refresh-anchor"></span>', unsafe_allow_html=True)
        col_btn_sair, col_btn, col_info = st.columns([0.24, 0.12, 0.64], vertical_alignment="center")
        with col_btn_sair:
            if st.button("🚪 Sair", key="btn_logout_sidebar", use_container_width=True, help="Encerrar sessão de usuário"):
                token_atual = cookie_manager.get("control_token") or st.query_params.get("ctoken")
                if token_atual:
                    db_manager.remover_sessao(token_atual)
                safe_delete_cookie(cookie_manager, "control_token")
                st.query_params.clear()
                for k in list(st.session_state.keys()):
                    del st.session_state[k]
                st.rerun()
        with col_btn:
            if st.button("🔄", key="btn_refresh_data", help="Atualizar dados agora (limpar cache e recarregar)"):
                trigger_refresh_data()
        with col_info:
            st.markdown(f"""
            <div style="display: flex; align-items: center; justify-content: flex-end; gap: var(--space-md);">
                <div style="text-align: right; border-right: 1px solid var(--border-color); padding-right: var(--space-md);">
                    <div style="color: var(--text-secondary); font-size: 0.65rem; text-transform: uppercase; letter-spacing: 1px;">Última Atualização</div>
                    <div style="display: flex; align-items: center; justify-content: flex-end; gap: 6px; color: #34d399; font-weight: 700; font-size: 0.85rem;">
                        <div style="width: 6px; height: 6px; background: #34d399; border-radius: 50%; box-shadow: 0 0 8px #34d399; animation: pulse 2s infinite;"></div>
                        {data_extracao.strftime('%d/%m/%Y %H:%M') if data_extracao else 'N/A'}
                    </div>
                </div>
                <div style="background: var(--surface-color); padding: 8px 16px; border-radius: 8px; border: 1px solid var(--border-color); box-shadow: inset 0 0 10px rgba(0,0,0,0.2);">
                    <span id="digital-clock" style="font-family: 'Space Grotesk', sans-serif; font-size: 1.1rem; font-weight: 700; color: var(--primary-color); letter-spacing: 1px;">{datetime.now().strftime('%H:%M:%S')}</span>
                </div>
            </div>
            """, unsafe_allow_html=True)

    # Filtros globais preservados em session_state (sem painel no topo)
    if st.session_state.get("active_tab_nav") == "📊 Relatórios":
        rel_per_ss = st.session_state.get("rel_global_periodo")
        filtro_data = rel_per_ss if (isinstance(rel_per_ss, (tuple, list)) and len(rel_per_ss) == 2) else (hoje_date, default_max)
        if user_nivel == "Usuario" and user_nome in lista_responsaveis:
            filtro_responsavel = [user_nome]
        else:
            rel_resp_ss = st.session_state.get("rel_global_resp", "Todos (Visão Global)")
            filtro_responsavel = filtro_responsaveis_all if rel_resp_ss == "Todos (Visão Global)" else [rel_resp_ss]
        rel_reg_ss = st.session_state.get("rel_global_regiao", "Todas (Visão Global)")
        if rel_reg_ss == "Todas (Visão Global)":
            filtro_regiao = lista_regioes_total
        else:
            filtro_regiao = [r for r in lista_regioes_total if str(r).upper().startswith(str(rel_reg_ss).upper())] or lista_regioes_total
    else:
        filtro_data = st.session_state.get("v_filter_date", (hoje_date, default_max))
        if user_nivel == "Usuario" and user_nome in lista_responsaveis:
            filtro_responsavel = [user_nome]
        else:
            resp_sel_saved = st.session_state.get("v_filter_resp_sel", "Todos")
            filtro_responsavel = filtro_responsaveis_all if resp_sel_saved == "Todos" else [resp_sel_saved]
        reg_sel_saved = st.session_state.get("v_filter_regiao_sel", "Todas")
        filtro_regiao = lista_regioes_total if reg_sel_saved == "Todas" else [reg_sel_saved]

    # Malha padrão
    filtro_malha = safe_sorted_unique(df_top[col_malha])

    if False:
        st.session_state['logged_in'] = False
        st.session_state['force_logout'] = True
        st.session_state['user_matricula'] = ""
        st.session_state['user_nome'] = ""
        st.session_state['user_nivel'] = ""
        st.session_state.pop('senha_provisoria', None)
        st.rerun()

    # Aplica filtros finais para gerar o df_filtered
    df_filtered = df[df['Responsavel'].isin(filtro_responsavel)]
    df_filtered = df_filtered[df_filtered[col_malha].isin(filtro_malha)]
    df_filtered = df_filtered[df_filtered[col_regiao].isin(filtro_regiao)]
    
    if isinstance(filtro_data, (tuple, list)):
        f_datas = list(filtro_data)
        if len(f_datas) >= 1:
            start_date = f_datas[0]
            end_date = f_datas[1] if len(f_datas) >= 2 else f_datas[0]
            
            # Filtro padrão de data
            mask_date = (df_filtered[col_filtro_data].dt.date >= start_date) & (df_filtered[col_filtro_data].dt.date <= end_date)
            
            # Garante que solicitações pendentes (Aprovadas/Em Elaboração) do passado não sumam (Backlog)
            mask_pendente_passado = (df_filtered['Is_Aprovada'] | df_filtered['Is_Elaboracao']) & (df_filtered[col_filtro_data].dt.date < start_date)
            
            df_filtered = df_filtered.loc[mask_date | mask_pendente_passado]

    # RECALCULA VARIÁVEIS DE KPI BASEADAS NO FILTRO ATUAL
    total_solicitacoes = len(df_filtered)
    mask_aprovada = (df_filtered['Is_Aprovada'] == True) if 'Is_Aprovada' in df_filtered.columns else pd.Series(True, index=df_filtered.index)
    qtd_atrasadas = len(df_filtered[mask_aprovada & (df_filtered['Status_Prazo'] == 'Atrasada')])
    qtd_urgencia = len(df_filtered[mask_aprovada & (df_filtered['Status_Prazo'] == 'Urgência')])
    qtd_alerta = len(df_filtered[df_filtered['Status_Prazo'] == 'Alerta de Prazo'])
    qtd_aprovadas = len(df_filtered[mask_aprovada])
    qtd_elaboracao = len(df_filtered[df_filtered['Is_Elaboracao'] == True]) if 'Is_Elaboracao' in df_filtered.columns else 0

    col_chi_calc = next((c for c in df_filtered.columns if c.strip().upper() == 'CHI' or c.startswith('CHI')), None)
    if col_chi_calc:
        df_chi_critico = df_filtered[mask_aprovada & (pd.to_numeric(df_filtered[col_chi_calc], errors='coerce').fillna(0) >= 1500)]
        qtd_chi_critico = len(df_chi_critico)
    else:
        df_chi_critico = df_filtered.iloc[0:0]
        qtd_chi_critico = 0

    col_alim_calc = next((c for c in df_filtered.columns if 'alim' in c.lower()), None)
    col_reg_calc = next((c for c in df_filtered.columns if 'regi' in c.lower()), None)
    map_alim_sigla, set_conj_restr, _ = db_manager.carregar_conjuntos_restritos()
    if col_alim_calc and set_conj_restr:
        def _is_restr_item(row):
            alim_val = row.get(col_alim_calc, '')
            reg_val = row.get(col_reg_calc, '') if col_reg_calc else None
            return db_manager.is_alimentador_restrito(alim_val, reg_val)
        df_conjunto_restrito = df_filtered[mask_aprovada & df_filtered.apply(_is_restr_item, axis=1)]
        qtd_conjunto_restrito = len(df_conjunto_restrito)
    else:
        df_conjunto_restrito = df_filtered.iloc[0:0]
        qtd_conjunto_restrito = 0
    
    # --- CABEÇALHO DE CONTROLE (movido para o topo) ---

    st.markdown("""
    <style>
        @keyframes pulse {
            0% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(52, 211, 153, 0.7); }
            70% { transform: scale(1); box-shadow: 0 0 0 10px rgba(52, 211, 153, 0); }
            100% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(52, 211, 153, 0); }
        }
        /* Estilização compacta do botão de refresh no cabeçalho */
        div[data-testid="element-container"]:has(#header-refresh-anchor) + div[data-testid="element-container"] div[data-testid="column"]:first-child {
            display: flex !important;
            justify-content: flex-end !important;
            align-items: center !important;
        }
        div[data-testid="element-container"]:has(#header-refresh-anchor) + div[data-testid="element-container"] div[data-testid="column"]:first-child div[data-testid="stButton"] button {
            height: 38px !important;
            min-height: 38px !important;
            width: 38px !important;
            border-radius: 8px !important;
            padding: 0 !important;
            font-size: 1.15rem !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            background: var(--surface-color) !important;
            border: 1px solid var(--border-color) !important;
            transition: all 0.2s ease !important;
        }
        div[data-testid="element-container"]:has(#header-refresh-anchor) + div[data-testid="element-container"] div[data-testid="column"]:first-child div[data-testid="stButton"] button:hover {
            border-color: #34d399 !important;
            color: #34d399 !important;
            box-shadow: 0 0 10px rgba(52, 211, 153, 0.3) !important;
            transform: rotate(45deg);
        }
    </style>
    """, unsafe_allow_html=True)

    # --- LAYOUT SIMÉTRICO VANGUARD (KPIs GERAIS) ---
    @st.dialog("📋 Detalhamento de Solicitações", width="large")
    def show_kpi_dialog(kpi_name, df_kpi):
        st.markdown(f"#### Mostrando: **{kpi_name}** ({len(df_kpi)} itens)")
        if df_kpi.empty:
            st.info("Nenhuma solicitação encontrada para este filtro.")
        else:
            if "Conjunto Restrito" in kpi_name and 'Conjunto' not in df_kpi.columns:
                df_kpi = df_kpi.copy()
                col_alim_kpi = next((c for c in df_kpi.columns if 'alim' in c.lower()), None)
                col_reg_kpi = next((c for c in df_kpi.columns if 'regi' in c.lower()), None)
                def _get_kpi_conj(row):
                    alim_val = row.get(col_alim_kpi, '') if col_alim_kpi else ''
                    reg_val = row.get(col_reg_kpi, '') if col_reg_kpi else None
                    return db_manager.obter_status_restricao_alimentador(alim_val, reg_val)
                df_kpi['Conjunto'] = df_kpi.apply(_get_kpi_conj, axis=1)
            st.markdown("""
            <div style="display: flex; gap: 14px; margin-bottom: 8px; font-size: 0.78rem; align-items: center; background: rgba(30, 41, 59, 0.4); padding: 5px 12px; border-radius: 6px; border: 1px solid rgba(255, 255, 255, 0.08);">
                <span style="display: flex; align-items: center; gap: 6px;">
                    <span style="width: 10px; height: 10px; background: rgba(220, 38, 38, 0.75); border-radius: 2px;"></span>
                    <span><strong>Pendente / Conjunto Restrito</strong></span>
                </span>
                <span style="display: flex; align-items: center; gap: 6px;">
                    <span style="width: 10px; height: 10px; background: rgba(249, 115, 22, 0.75); border-radius: 2px;"></span>
                    <span><strong>Conferir BI (Divergente)</strong></span>
                </span>
                <span style="display: flex; align-items: center; gap: 6px;">
                    <span style="width: 10px; height: 10px; background: rgba(16, 185, 129, 0.75); border-radius: 2px;"></span>
                    <span><strong>E-mail Confirmado</strong></span>
                </span>
            </div>
            """, unsafe_allow_html=True)
            renderizar_tabela_detalhada_estilizada(df_kpi, col_situacao=col_situacao, height=480)

    # Âncora única para o CSS targeting
    st.markdown('<div id="kpi-columns-anchor"></div>', unsafe_allow_html=True)
    st.markdown("""
    <style>
    /* Transforma a coluna que vem logo após a âncora no referencial relativo */
    div[data-testid="element-container"]:has(#kpi-columns-anchor) + div[data-testid="element-container"] div[data-testid="column"] {
        position: relative !important;
    }
    /* Estilização e alinhamento uniforme dos botões de ação dos KPIs */
    div[data-testid="element-container"]:has(#kpi-columns-anchor) + div[data-testid="element-container"] div[data-testid="column"] div[data-testid="stButton"] button {
        height: 32px !important;
        min-height: 32px !important;
        font-size: 0.76rem !important;
        font-weight: 600 !important;
        border-radius: 8px !important;
        padding: 2px 4px !important;
        margin-top: 6px !important;
    }
    </style>
    """, unsafe_allow_html=True)

    kpi_col1, kpi_col2, kpi_col3, kpi_col4, kpi_col5, kpi_col6, kpi_col7, kpi_col8 = st.columns(8)
    
    with kpi_col1:
        premium_metric_card("Total Geral", total_solicitacoes, icon_name="people", color="#3b82f6", is_vanguard=True)
        if st.button("Total Geral", key="kpi_btn_fila", use_container_width=True):
            show_kpi_dialog("Total Geral", df_filtered)
    
    with kpi_col2:
        premium_metric_card("Solicitações Atrasadas", qtd_atrasadas, icon_name="timer", color="#f87171")
        if st.button("Atrasadas", key="kpi_btn_atrasados", use_container_width=True):
            show_kpi_dialog("Solicitações Atrasadas", df_filtered[mask_aprovada & (df_filtered['Status_Prazo'] == 'Atrasada')])

    with kpi_col3:
        premium_metric_card("Foras do Prazo (Caixa)", qtd_urgencia, icon_name="flash", color="#fbbf24")
        if st.button("Fora do Prazo", key="kpi_btn_urgentes", use_container_width=True):
            show_kpi_dialog("Foras do Prazo (Caixa)", df_filtered[mask_aprovada & (df_filtered['Status_Prazo'] == 'Urgência')])

    with kpi_col4:
        premium_metric_card("Limite do DEC", qtd_chi_critico, icon_name="danger", color="#f97316")
        if st.button("Limite do DEC", key="kpi_btn_chi", use_container_width=True):
            show_kpi_dialog("Solicitações no Limite do DEC (CHI ≥ 1500)", df_chi_critico)

    with kpi_col5:
        premium_metric_card("Conjunto Restrito", qtd_conjunto_restrito, icon_name="danger", color="#e11d48")
        if st.button("Conj. Restrito", key="kpi_btn_conj_restr", use_container_width=True):
            show_kpi_dialog("Solicitações em Conjunto Restrito", df_conjunto_restrito)
        
    with kpi_col6:
        premium_metric_card("8 Dias - Prazo p/ Aviso", qtd_alerta, icon_name="info", color="#818cf8")
        if st.button("Aviso (8 dias)", key="kpi_btn_alertas", use_container_width=True):
            show_kpi_dialog("8 dias - Prazo p/ Enviar Aviso", df_filtered[df_filtered['Status_Prazo'] == 'Alerta de Prazo'])
        
    with kpi_col7:
        premium_metric_card("Total Em elaboração", qtd_elaboracao, icon_name="edit", color="#38bdf8")
        if st.button("Em elaboração", key="kpi_btn_elaboracao", use_container_width=True):
            show_kpi_dialog("Total Em elaboração", df_filtered[df_filtered['Is_Elaboracao'] == True])
        
    with kpi_col8:
        premium_metric_card("Total de Aprovadas", qtd_aprovadas, icon_name="tick", color="#34d399")
        if st.button("Aprovadas", key="kpi_btn_aprovadas", use_container_width=True):
            show_kpi_dialog("Total de Aprovadas", df_filtered[df_filtered['Is_Aprovada'] == True])

    # Automação de Snapshot Diário (Pós-processamento dos KPIs)
    tratar_snapshot_diario(total_solicitacoes, qtd_atrasadas, qtd_alerta, qtd_urgencia, (total_solicitacoes - qtd_atrasadas))

    # 3. ABAS DE VISUALIZAÇÃO (Symmetry Mode - Responsivo)
    user_role = getattr(st.session_state, "user_nivel", "ADM")
    if user_role in ["Gerencial", "ADM"]:
        abas = ["📅 Calendário", "📊 Relatórios", "🏙️ Visão por Malha", "🗺️ Visão por Região", "📋 Dados Detalhados"]
    elif user_role == "SubGerencial":
        abas = ["📅 Calendário", "🏙️ Visão por Malha", "🗺️ Visão por Região", "📋 Dados Detalhados"]
    else:
        abas = ["📅 Calendário", "📋 Dados Detalhados"]
    
    # Nível ADM vê Configurações
    if user_role == "ADM":
        abas.append("⚙️ Configurações")
        
    # Recupera a aba ativa ou usa a primeira
    default_tab = st.session_state.get("active_tab_nav", abas[0])
    if default_tab not in abas:
        default_tab = abas[0]
        
    # CSS para transformar o st.segmented_control num clone visual do st.tabs escuro com cyan
    st.markdown("""
    <style>
    /* Remove o fundo cinza contínuo do segmented control e cria o espaçamento entre as abas */
    div[data-testid="stSegmentedControl"] {
        background-color: transparent !important;
        padding: 0 !important;
        gap: 8px !important;
        margin-bottom: 25px !important;
    }
    
    /* Remove a pílula de animação padrão do BaseWeb que desliza atrás dos botões */
    div[data-testid="stSegmentedControl"] > div > div:first-child {
        display: none !important;
    }
    
    /* Estilo de cada "Aba" INATIVA (separadas umas das outras) */
    div[data-testid="stSegmentedControl"] label {
        background-color: var(--secondary-background-color) !important;
        border: 1px solid rgba(128, 128, 128, 0.2) !important;
        border-radius: 8px !important;
        min-height: 55px !important;
        height: 55px !important;
        padding: 0px 20px !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        border-bottom: 3px solid rgba(128, 128, 128, 0.2) !important;
        margin-right: 5px !important;
    }
    
    /* Fonte das abas */
    div[data-testid="stSegmentedControl"] p,
    div[data-testid="stSegmentedControl"] span {
        font-size: 15px !important;
        font-weight: 600 !important;
        color: var(--text-color) !important;
        opacity: 0.8 !important;
    }
    
    /* Estilo da aba ATIVA usando as cores primárias do Streamlit */
    div[data-testid="stSegmentedControl"] label[data-checked="true"],
    div[data-testid="stSegmentedControl"] label:has(input:checked) {
        border: 1px solid var(--primary-color) !important;
        border-bottom: 3px solid var(--primary-color) !important;
    }
    
    div[data-testid="stSegmentedControl"] label[data-checked="true"] p,
    div[data-testid="stSegmentedControl"] label:has(input:checked) p,
    div[data-testid="stSegmentedControl"] label[data-checked="true"] span,
    div[data-testid="stSegmentedControl"] label:has(input:checked) span {
        color: var(--primary-color) !important;
        opacity: 1 !important;
    }
    
    /* Aumenta a margem abaixo da linha divisória (---) para afastar os cards ainda mais */
    hr {
        margin-top: 10px !important;
        margin-bottom: 35px !important;
    }
    </style>
    """, unsafe_allow_html=True)
    
    chosen_tab = st.segmented_control("Navegação", abas, default=default_tab, key="active_tab_nav", label_visibility="collapsed", width="stretch")
    
    # Se o usuário não selecionar nada (desmarcar), forçamos para a aba padrão para evitar tela em branco
    if not chosen_tab:
        chosen_tab = default_tab
        
    st.markdown("---")

    # --- RENDERIZAÇÃO DAS ABAS ---
    
    # ABA: CALENDÁRIO
    if chosen_tab == "📅 Calendário":
        with st.container():
            render_tab_calendario(df_filtered)

    # --- ABA 0: EQUIPE (DIVISÃO DE TRABALHO) ---
    if chosen_tab == "👥 Responsáveis":
        with st.container():
            st.subheader("Análise por Responsável (Divisão de Trabalho)")
            
            # Agrupamento por Responsável
            df_equipe_agg = df_filtered.copy()
            # Encurtamento de nomes local para exibição
            def short_name(name):
                if not isinstance(name, str) or not name: return name
                parts = name.strip().split()
                if len(parts) >= 2:
                    first = parts[0].upper()
                    second = parts[1].upper()
                    if first == 'GABRIEL':
                        if 'LEANDRO' in second:
                            return "Gabriel Leandro"
                        elif 'LEONARDO' in second:
                            return "Gabriel Leonardo"
                    return f"{parts[0]} {parts[1][0]}."
                return name
    
            df_equipe_agg['Responsavel'] = df_equipe_agg['Responsavel'].apply(short_name)
            mask_aprov = (df_equipe_agg['Is_Aprovada'] == True) if 'Is_Aprovada' in df_equipe_agg.columns else pd.Series(True, index=df_equipe_agg.index)
            df_equipe_agg['Aprovada_Atrasada'] = mask_aprov & (df_equipe_agg['Status_Prazo'] == 'Atrasada')
            df_equipe_agg['Aprovada_Urgencia'] = mask_aprov & (df_equipe_agg['Status_Prazo'] == 'Urgência')
            
            df_equipe_agg = df_equipe_agg.groupby('Responsavel').agg(
                Total=('Status_Prazo', 'count'),
                Em_Elaboracao=('Is_Elaboracao', 'sum'),
                Atrasadas=('Aprovada_Atrasada', 'sum'),
                Urgencia=('Aprovada_Urgencia', 'sum'),
                Alertas=('Status_Prazo', lambda x: (x == 'Alerta de Prazo').sum())
            ).reset_index()
    
            # Garante que as colunas sejam numéricas para evitar erros de cálculo
            for col in ['Total', 'Em_Elaboracao', 'Atrasadas', 'Urgencia', 'Alertas']:
                df_equipe_agg[col] = pd.to_numeric(df_equipe_agg[col], errors='coerce').fillna(0)
            df_equipe_agg['Total Critico'] = df_equipe_agg['Atrasadas'] + df_equipe_agg['Urgencia'] + df_equipe_agg['Alertas']
            df_equipe_agg = df_equipe_agg.sort_values('Total', ascending=False)
    
            if not df_equipe_agg.empty:
                col_e1, col_e2 = st.columns(2)
                with col_e1: render_volume_by_responsible(df_equipe_agg)
                with col_e2: render_delays_by_responsible(df_equipe_agg)
    
            st.markdown("##### Detalhamento por Equipe")
            cols_map = {
                'Responsavel': 'Responsável',
                'Total': 'Total na Tela',
                'Em_Elaboracao': 'Em Elaboração',
                'Alertas': 'Aprovadas (Com 8 Dias)',
                'Atrasadas': 'Aprovadas (< 8 Dias)',
                'Urgencia': 'Caixa de Urgência',
                'Total Critico': 'Demanda do Dia'
            }
            cols_order = [
                'Responsável',
                'Total na Tela',
                'Em Elaboração',
                'Aprovadas (Com 8 Dias)',
                'Aprovadas (< 8 Dias)',
                'Caixa de Urgência',
                'Demanda do Dia'
            ]
            df_equipe_display = df_equipe_agg.rename(columns=cols_map)[cols_order]
            st.dataframe(df_equipe_display, use_container_width=True, hide_index=True)

    # --- ABA 1: MALHAS ---
    if chosen_tab == "🏙️ Visão por Malha":
        with st.container():
            st.subheader("Análise Consolidada por Malha")
            df_malha_agg = df_filtered.groupby(col_malha).agg(
                Total=('Status_Prazo', 'count'),
                Atrasadas=('Status_Prazo', lambda x: x.isin(['Atrasada']).sum())
            ).reset_index()
            
            # Garante que as colunas sejam numéricas (evita erro: str / int)
            df_malha_agg['Total'] = pd.to_numeric(df_malha_agg['Total'], errors='coerce').fillna(0)
            df_malha_agg['Atrasadas'] = pd.to_numeric(df_malha_agg['Atrasadas'], errors='coerce').fillna(0)
    
            df_malha_agg['% Atraso'] = (df_malha_agg['Atrasadas'] / df_malha_agg['Total'] * 100).round(1)
            df_malha_agg = df_malha_agg.sort_values('Total', ascending=False)
            
            if not df_malha_agg.empty:
                col_m1, col_m2 = st.columns(2)
                with col_m1: render_volume_by_mesh(df_malha_agg, col_malha)
                with col_m2: render_delays_by_mesh(df_malha_agg, col_malha)
    
            st.dataframe(df_malha_agg, use_container_width=True, hide_index=True)

    # --- ABA 2: REGIÕES ---
    if chosen_tab == "🗺️ Visão por Região":
        with st.container():
            st.subheader("Análise Consolidada por Região")
            df_reg_base = df_filtered.assign(
                Aprov_Atrasada=mask_aprovada & (df_filtered['Status_Prazo'] == 'Atrasada'),
                Aprov_Urgencia=mask_aprovada & (df_filtered['Status_Prazo'] == 'Urgência')
            )
            df_regiao_agg = df_reg_base.groupby(col_regiao).agg(
                Total=('Status_Prazo', 'count'),
                Atrasadas=('Aprov_Atrasada', 'sum'),
                Urgencia=('Aprov_Urgencia', 'sum'),
                Alertas=('Status_Prazo', lambda x: (x == 'Alerta de Prazo').sum())
            ).reset_index()
    
            # Garante que as colunas sejam numéricas
            for col in ['Total', 'Atrasadas', 'Urgencia', 'Alertas']:
                df_regiao_agg[col] = pd.to_numeric(df_regiao_agg[col], errors='coerce').fillna(0)
    
            df_regiao_agg['Total Critico'] = df_regiao_agg['Atrasadas'] + df_regiao_agg['Urgencia'] + df_regiao_agg['Alertas']
            df_regiao_agg = df_regiao_agg.sort_values('Total', ascending=False)
            
            # Filtro de peso se disponível
            if 'Peso' in df_filtered.columns:
                regioes_selecionadas = st.multiselect("Regiões para Qtde x Peso", options=df_regiao_agg[col_regiao].tolist(), default=df_regiao_agg[col_regiao].tolist()[:5])
                if regioes_selecionadas:
                    df_peso_base = df_filtered[df_filtered[col_regiao].isin(regioes_selecionadas)].copy()
                    df_peso_agg = df_peso_base.groupby([col_regiao, 'Peso']).size().reset_index(name='Quantidade')
                    if not df_peso_agg.empty:
                        render_qty_x_weight_chart(df_peso_agg, col_regiao)
    
            st.dataframe(df_regiao_agg.rename(columns={
                col_regiao: 'Região',
                'Atrasadas': 'Aprovadas (<8 Dias)',
                'Alertas': 'Aprovadas (com 8 dias)',
                'Urgencia': 'Fora do prazo',
                'Total Critico': 'Demanda do dia'
            }), use_container_width=True, hide_index=True)

    # --- ABA 3: DETALHES (Modularizado) ---
    if chosen_tab == "📋 Dados Detalhados":
        with st.container():
            import inspect, importlib, views.tab_detalhes as _tab_det_mod
            if "period_presets" not in inspect.signature(render_tab_detalhes).parameters:
                importlib.reload(_tab_det_mod)
                render_tab_detalhes = _tab_det_mod.render_tab_detalhes
            period_presets_det = {
                "8D": (hoje_date, date_du8),
                "9D": (hoje_date, date_du9),
                "10D": (hoje_date, date_du10),
                "11D": (hoje_date, date_du11),
                "TODOS": (hoje_date, max_date),
            }
            render_tab_detalhes(df_filtered, col_situacao, period_presets=period_presets_det)

    # --- ABA 4: RELATÓRIOS & GESTÃO ---
    if chosen_tab == "📊 Relatórios":
        st.markdown("""
        <style>
            section[data-testid="stSidebar"] {
                display: none !important;
            }
            [data-testid="stSidebarCollapsedControl"] {
                display: none !important;
            }
        </style>
        """, unsafe_allow_html=True)
        with st.container():
            conn_app = None
            try:
                conn_app = db_manager.get_connection_config(read_only=True)
                hoje_str = db_manager.get_agora_br().strftime('%Y-%m-%d')
                
                # Juntar com usuários para ter o nome (trazendo todo o histórico e com fallback inteligente de matrícula)
                query_eventos = f"""
                    SELECT e.*, COALESCE(u.nome, u_fb.nome, 'Não Atribuído') as nome_responsavel 
                    FROM eventos_diarios e 
                    LEFT JOIN usuarios u ON lower(e.matricula_responsavel) = lower(u.matricula)
                    LEFT JOIN usuarios u_fb ON (
                        length(e.matricula_responsavel) = 6 
                        AND lower(substr(e.matricula_responsavel, 1, 1)) = lower(substr(u_fb.matricula, 1, 1))
                        AND '0' || substr(e.matricula_responsavel, 2) = substr(u_fb.matricula, 2)
                    )
                """
                df_eventos_all = pd.read_sql(query_eventos, conn_app)
                
                if not df_eventos_all.empty:
                    # Extrair apenas a data (YYYY-MM-DD)
                    df_eventos_all['data'] = pd.to_datetime(df_eventos_all['data_evento']).dt.strftime('%Y-%m-%d')
                    
                    import plotly.express as px

                    # --- Filtro Global da Aba Relatórios (engloba todos os gráficos, exceto Transição de Regiões) ---
                    todos_usuarios_d1 = sorted([u for u in df_eventos_all['nome_responsavel'].dropna().unique().tolist() if u != 'Não Atribuído'])
                    regioes_opcoes_rel = ["Todas (Visão Global)"] + db_manager.get_lista_regioes_eventos()
                    hoje = date.today()
                    limite_inferior = date(2026, 7, 7)
                    data_inicio_padrao = max(limite_inferior, hoje - timedelta(days=15))

                    col_rel_resp, col_rel_reg, _ = st.columns([2.0, 1.4, 3.6])
                    with col_rel_resp:
                        rel_resp = st.selectbox(
                            "Selecione o Responsável:",
                            options=["Todos (Visão Global)"] + todos_usuarios_d1,
                            key="rel_global_resp"
                        )
                    with col_rel_reg:
                        rel_reg = st.selectbox(
                            "Selecione a Região:",
                            options=regioes_opcoes_rel,
                            key="rel_global_regiao"
                        )

                    # --- Análise por Responsável (Divisão de Trabalho) ---
                    st.markdown("---")
                    col_tit_eq, col_per_lbl, col_per_inp, col_per_btns = st.columns([2.3, 0.5, 1.35, 2.35], vertical_alignment="center")
                    with col_tit_eq:
                        st.subheader("Análise por Responsável")
                    with col_per_lbl:
                        st.markdown("<div style='font-size:0.85rem; font-weight:600; text-align:right;'>Período</div>", unsafe_allow_html=True)
                    with col_per_inp:
                        rel_datas = st.date_input(
                            "Período",
                            value=(hoje, date_du11),
                            min_value=limite_inferior,
                            max_value=max_value_picker,
                            format="DD/MM/YYYY",
                            label_visibility="collapsed",
                            key="rel_global_periodo"
                        )
                    with col_per_btns:
                        st.markdown("""
                            <style>
                            div[data-testid="stHorizontalBlock"] div[data-testid="stButton"] button[kind="secondary"] {
                                white-space: nowrap !important;
                                padding: 2px 6px !important;
                                font-size: 0.74rem !important;
                                font-weight: 600 !important;
                                height: 38px !important;
                                min-height: 38px !important;
                                line-height: 1 !important;
                            }
                            </style>
                        """, unsafe_allow_html=True)
                        def _set_rel_periodo(dt_ini, dt_fim):
                            st.session_state["rel_global_periodo"] = (max(limite_inferior, dt_ini), dt_fim)
                        rb1, rb2, rb3, rb4, rb5 = st.columns([0.9, 0.9, 1.0, 1.0, 1.2])
                        rb1.button("8D", key="btn_rel_8d", use_container_width=True, on_click=_set_rel_periodo, args=(hoje, date_du8), help="Hoje até o 8º Dia Útil")
                        rb2.button("9D", key="btn_rel_9d", use_container_width=True, on_click=_set_rel_periodo, args=(hoje, date_du9), help="Hoje até o 9º Dia Útil")
                        rb3.button("10D", key="btn_rel_10d", use_container_width=True, on_click=_set_rel_periodo, args=(hoje, date_du10), help="Hoje até o 10º Dia Útil")
                        rb4.button("11D", key="btn_rel_11d", use_container_width=True, on_click=_set_rel_periodo, args=(hoje, date_du11), help="Hoje até o 11º Dia Útil")
                        rb5.button("TODOS", key="btn_rel_todos", use_container_width=True, on_click=_set_rel_periodo, args=(limite_inferior, max_value_picker), help="Todo o período disponível (passado e futuro)")
                    df_equipe_agg = df.copy()
                    if isinstance(rel_datas, (tuple, list)) and len(rel_datas) == 2 and col_filtro_data in df_equipe_agg.columns:
                        dt_ini_eq, dt_fim_eq = rel_datas[0], rel_datas[1]
                        s_dt_eq_date = pd.to_datetime(df_equipe_agg[col_filtro_data], errors='coerce').dt.date
                        mask_backlog_eq = df_equipe_agg.get('Is_Aprovada', pd.Series(False, index=df_equipe_agg.index)) | df_equipe_agg.get('Is_Elaboracao', pd.Series(False, index=df_equipe_agg.index))
                        df_equipe_agg = df_equipe_agg[(s_dt_eq_date <= dt_fim_eq) & ((s_dt_eq_date >= dt_ini_eq) | mask_backlog_eq)]
                    if rel_resp != "Todos (Visão Global)":
                        df_equipe_agg = df_equipe_agg[df_equipe_agg['Responsavel'] == rel_resp]
                    if rel_reg != "Todas (Visão Global)" and col_regiao in df_equipe_agg.columns:
                        df_equipe_agg = df_equipe_agg[df_equipe_agg[col_regiao].astype(str).str.upper().str.startswith(rel_reg.upper())]

                    def _short_name_rel(name):
                        if not isinstance(name, str) or not name:
                            return name
                        parts = name.strip().split()
                        if len(parts) >= 2:
                            first = parts[0].upper()
                            second = parts[1].upper()
                            if first == 'GABRIEL':
                                if 'LEANDRO' in second:
                                    return "Gabriel Leandro"
                                elif 'LEONARDO' in second:
                                    return "Gabriel Leonardo"
                            return f"{parts[0]} {parts[1][0]}."
                        return name

                    df_equipe_agg['Responsavel'] = df_equipe_agg['Responsavel'].apply(_short_name_rel)
                    mask_aprov_rel = (df_equipe_agg['Is_Aprovada'] == True) if 'Is_Aprovada' in df_equipe_agg.columns else pd.Series(True, index=df_equipe_agg.index)
                    df_equipe_agg['Aprovada_Atrasada'] = mask_aprov_rel & (df_equipe_agg['Status_Prazo'] == 'Atrasada')
                    df_equipe_agg['Aprovada_Urgencia'] = mask_aprov_rel & (df_equipe_agg['Status_Prazo'] == 'Urgência')

                    df_equipe_agg = df_equipe_agg.groupby('Responsavel').agg(
                        Total=('Status_Prazo', 'count'),
                        Em_Elaboracao=('Is_Elaboracao', 'sum'),
                        Atrasadas=('Aprovada_Atrasada', 'sum'),
                        Urgencia=('Aprovada_Urgencia', 'sum'),
                        Alertas=('Status_Prazo', lambda x: (x == 'Alerta de Prazo').sum())
                    ).reset_index()

                    for col_eq in ['Total', 'Em_Elaboracao', 'Atrasadas', 'Urgencia', 'Alertas']:
                        df_equipe_agg[col_eq] = pd.to_numeric(df_equipe_agg[col_eq], errors='coerce').fillna(0)
                    df_equipe_agg['Total Critico'] = df_equipe_agg['Atrasadas'] + df_equipe_agg['Urgencia'] + df_equipe_agg['Alertas']
                    df_equipe_agg = df_equipe_agg.sort_values('Total', ascending=False)

                    if not df_equipe_agg.empty:
                        col_e1, col_e2 = st.columns(2)
                        with col_e1: render_volume_by_responsible(df_equipe_agg)
                        with col_e2: render_delays_by_responsible(df_equipe_agg)

                    st.markdown("##### Detalhamento por Equipe")
                    cols_map_rel = {
                        'Responsavel': 'Responsável',
                        'Total': 'Total na Tela',
                        'Em_Elaboracao': 'Em Elaboração',
                        'Alertas': 'Aprovadas (Com 8 Dias)',
                        'Atrasadas': 'Aprovadas (< 8 Dias)',
                        'Urgencia': 'Caixa de Urgência',
                        'Total Critico': 'Demanda do Dia'
                    }
                    cols_order_rel = [
                        'Responsável',
                        'Total na Tela',
                        'Em Elaboração',
                        'Aprovadas (Com 8 Dias)',
                        'Aprovadas (< 8 Dias)',
                        'Caixa de Urgência',
                        'Demanda do Dia'
                    ]
                    df_equipe_display_rel = df_equipe_agg.rename(columns=cols_map_rel)[cols_order_rel]
                    st.dataframe(df_equipe_display_rel, use_container_width=True, hide_index=True)

                    # --- Gráfico 3: Performance por Técnico ---
                    st.markdown("---")
                    col_tit_perf, col_pd_lbl, col_pd_perio, _ = st.columns([2.0, 0.5, 1.4, 3.1], vertical_alignment="center")
                    with col_tit_perf:
                        st.subheader("Performance por Técnico")
                    with col_pd_lbl:
                        st.markdown("<div style='font-size:0.85rem; font-weight:600; text-align:right;'>Período</div>", unsafe_allow_html=True)
                    with col_pd_perio:
                        datas_perf_dem = st.date_input(
                            "Período",
                            value=(data_inicio_padrao, hoje),
                            min_value=limite_inferior,
                            max_value=hoje,
                            format="DD/MM/YYYY",
                            label_visibility="collapsed",
                            key="perf_dem_periodo"
                        )

                    # Estilo CSS global para garantir alinhamento dos seletores e mover o menu do gráfico (modebar) para o rodapé
                    st.markdown("""
                        <style>
                        div[data-testid="stDateInput"], div[data-testid="stDateInput"] > div {
                            max-width: 270px !important;
                        }
                        /* Reposiciona a barra de ferramentas/menu (modebar) para a parte inferior direita do gráfico */
                        div[class*="drilldown_perf"] .modebar-container,
                        div[class*="drilldown_perf"] .plotly .modebar-container {
                            top: auto !important;
                            bottom: 2px !important;
                            right: 15px !important;
                        }
                        div[class*="drilldown_perf"] .modebar {
                            background: transparent !important;
                        }
                        </style>
                    """, unsafe_allow_html=True)

                    resp_d1 = None if rel_resp == "Todos (Visão Global)" else rel_resp
                    datas_d1 = datas_perf_dem

                    if not resp_d1:
                        st.info("Selecione um responsável específico no filtro acima para visualizar a Performance por Técnico.")
                    elif resp_d1 and len(datas_d1) == 2:
                        d1_inicio, d1_fim = datas_d1
                        df_perf = db_manager.get_performance_d1(resp_d1, data_inicio=d1_inicio.strftime('%Y-%m-%d'), data_fim=d1_fim.strftime('%Y-%m-%d'))
                        
                        # Recarrega o submódulo caso o runtime do Streamlit retenha cache antigo em memória
                        if not df_perf.empty and 'Pendentes_Iniciadas_Dia' not in df_perf.columns:
                            import importlib
                            importlib.reload(db_manager)
                            df_perf = db_manager.get_performance_d1(resp_d1, data_inicio=d1_inicio.strftime('%Y-%m-%d'), data_fim=d1_fim.strftime('%Y-%m-%d'))

                        if not df_perf.empty:
                            for c_req in ['Novas', 'Tratadas', 'Iniciadas', 'Enviadas_Condis', 'Elaboradas', 'Elaboradas_Hoje_Ontem', 'Elaboradas_Mais_2_Dias', 'Reprovadas', 'Pendentes_Iniciadas_Dia', 'Pendentes_Dias_Anteriores']:
                                if c_req not in df_perf.columns:
                                    if c_req == 'Elaboradas_Hoje_Ontem':
                                        df_perf[c_req] = df_perf.get('Elaboradas', 0)
                                    elif c_req == 'Pendentes_Dias_Anteriores':
                                        df_perf[c_req] = df_perf.get('Pendentes_Iniciadas', 0)
                                    else:
                                        df_perf[c_req] = 0
                                df_perf[c_req] = df_perf[c_req].fillna(0).astype(int)

                            df_perf['Data_Exibicao'] = pd.to_datetime(df_perf['Data']).dt.strftime('%d/%m/%Y')
                            
                            import plotly.graph_objects as go
                            fig_d1 = go.Figure()
                            
                            # 1. Aprovadas no dia
                            fig_d1.add_trace(go.Bar(
                                x=df_perf['Data_Exibicao'], 
                                y=df_perf['Novas'], 
                                name='Aprovadas no dia',
                                marker_color='#3b82f6',
                                text=df_perf['Novas'],
                                textposition='outside'
                            ))
                            # 2. Em elaboração (+2 dias)
                            fig_d1.add_trace(go.Bar(
                                x=df_perf['Data_Exibicao'], 
                                y=df_perf['Pendentes_Dias_Anteriores'], 
                                name='Em elaboração (+2 dias)',
                                marker_color='#ef4444',
                                text=df_perf['Pendentes_Dias_Anteriores'],
                                textposition='outside'
                            ))
                            # 3. Em elaboração (Hoje e ontem)
                            fig_d1.add_trace(go.Bar(
                                x=df_perf['Data_Exibicao'], 
                                y=df_perf['Pendentes_Iniciadas_Dia'], 
                                name='Em elaboração (Hoje e ontem)',
                                marker_color='#eab308',
                                text=df_perf['Pendentes_Iniciadas_Dia'],
                                textposition='outside'
                            ))
                            tem_dados_marco_zero = any(df_perf['Data'] >= '2026-10-26')
                            
                            if tem_dados_marco_zero:
                                df_perf['Condis_Ou_Legado'] = df_perf.apply(
                                    lambda r: r['Tratadas'] if str(r['Data']) < '2026-10-26' else r['Enviadas_Condis'], axis=1
                                )
                                # 4. Elaboradas/Em analise (+2 dias)
                                fig_d1.add_trace(go.Bar(
                                    x=df_perf['Data_Exibicao'], 
                                    y=df_perf['Elaboradas_Mais_2_Dias'], 
                                    name='Elaboradas/Em analise (+2 dias)',
                                    marker_color='#1e293b',
                                    text=df_perf['Elaboradas_Mais_2_Dias'],
                                    textposition='outside'
                                ))
                                # 5. Elaboradas/Em analise (Hoje e ontem)
                                fig_d1.add_trace(go.Bar(
                                    x=df_perf['Data_Exibicao'], 
                                    y=df_perf['Elaboradas_Hoje_Ontem'], 
                                    name='Elaboradas/Em analise (Hoje e ontem)',
                                    marker_color='rgb(255, 128, 64)',
                                    text=df_perf['Elaboradas_Hoje_Ontem'],
                                    textposition='outside'
                                ))
                                # 6. Enviadas ao Condis
                                fig_d1.add_trace(go.Bar(
                                    x=df_perf['Data_Exibicao'], 
                                    y=df_perf['Condis_Ou_Legado'], 
                                    name='Enviadas ao Condis',
                                    marker_color='#10b981',
                                    text=df_perf['Condis_Ou_Legado'],
                                    textposition='outside'
                                ))
                                # 7. Reprovadas/Canceladas
                                fig_d1.add_trace(go.Bar(
                                    x=df_perf['Data_Exibicao'], 
                                    y=df_perf['Reprovadas'], 
                                    name='Reprovadas/Canceladas',
                                    marker_color='#f97316',
                                    text=df_perf['Reprovadas'],
                                    textposition='outside'
                                ))
                                nomes_series = [
                                    'Aprovadas no dia', 
                                    'Em elaboração (+2 dias)', 
                                    'Em elaboração (Hoje e ontem)', 
                                    'Elaboradas/Em analise (+2 dias)', 
                                    'Elaboradas/Em analise (Hoje e ontem)', 
                                    'Enviadas ao Condis', 
                                    'Reprovadas/Canceladas'
                                ]
                            else:
                                fig_d1.add_trace(go.Bar(
                                    x=df_perf['Data_Exibicao'], 
                                    y=df_perf['Tratadas'], 
                                    name='Tratadas/Reprovadas',
                                    marker_color='#10b981',
                                    text=df_perf['Tratadas'],
                                    textposition='outside'
                                ))
                                nomes_series = [
                                    'Aprovadas no dia', 
                                    'Em elaboração (+2 dias)', 
                                    'Em elaboração (Hoje e ontem)', 
                                    'Tratadas/Reprovadas'
                                ]
                                                        
                            fig_d1.update_layout(
                                xaxis_title="Data",
                                yaxis_title="Quantidade",
                                barmode='group',
                                hovermode='x unified',
                                margin=dict(l=10, r=10, t=35, b=50),
                                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0)
                            )
                            fig_d1.update_xaxes(type='category')
                            with st.container(key=f"box_drilldown_perf_{resp_d1}"):
                                event_d1 = st.plotly_chart(
                                    fig_d1, 
                                    use_container_width=True, 
                                    on_select="rerun", 
                                    selection_mode="points", 
                                    key=f"drilldown_perf_{resp_d1}",
                                    config={"displaylogo": False}
                                )

                            # Interatividade Drill-down: Tabela Quantitativa e Detalhada por Região e Situação ao clicar na coluna
                            pt_sel = None
                            if event_d1 and isinstance(event_d1, dict) and "selection" in event_d1:
                                pts = event_d1["selection"].get("points", [])
                                if pts:
                                    pt_sel = pts[0]

                            if pt_sel:
                                data_clicada = pt_sel.get("x")
                                curve_num = pt_sel.get("curve_number", 0)
                                nome_serie = nomes_series[curve_num] if curve_num < len(nomes_series) else 'Aprovadas no dia'
                                
                                st.markdown(f"#### 🔍 {nome_serie} [{data_clicada}] [{resp_d1}]")
                                df_drill = db_manager.get_detalhe_drilldown_performance(resp_d1, data_clicada, nome_serie)
                                
                                if not df_drill.empty:
                                    is_aprovadas = 'aprovada' in nome_serie.lower() or 'nova' in nome_serie.lower()
                                    if is_aprovadas:
                                        col_reg, col_det = st.columns([1.2, 2.8])
                                        with col_reg:
                                            st.markdown("**Por Região**")
                                            s_cont = df_drill['Região'].value_counts()
                                            df_reg_resumo = pd.DataFrame({'Região': s_cont.index, 'Quantidade': s_cont.values})
                                            st.dataframe(df_reg_resumo, hide_index=True, use_container_width=True)
                                        with col_det:
                                            st.markdown("**📋 Solicitações Detalhadas**")
                                            st.dataframe(df_drill, hide_index=True, use_container_width=True)
                                    else:
                                        col_q, col_sit = st.columns([1.5, 2.5])
                                        with col_q:
                                            st.markdown("**Por Região**")
                                            s_cont = df_drill['Região'].value_counts()
                                            df_reg_resumo = pd.DataFrame({'Região': s_cont.index, 'Quantidade': s_cont.values})
                                            st.dataframe(df_reg_resumo, hide_index=True, use_container_width=True)
                                        with col_sit:
                                            st.markdown("**Por Situação Apurada**")
                                            s_sit = df_drill['Situação'].value_counts()
                                            df_sit_resumo = pd.DataFrame({'Situação': s_sit.index, 'Quantidade': s_sit.values})
                                            st.dataframe(df_sit_resumo, hide_index=True, use_container_width=True)

                                        with st.expander("📋 Ver Lista Detalhada de Solicitações", expanded=True):
                                            st.dataframe(df_drill, hide_index=True, use_container_width=True)
                                else:
                                    st.info("Nenhuma solicitação encontrada para este ponto.")
                        else:
                            st.warning(f"Não há dados consolidados para {resp_d1} no período selecionado.")

                        # --- Novo Gráfico: Produtividade Média (CONDIS vs. Retenção) e Dias Parados ---
                        if not hasattr(db_manager, 'get_resumo_produtividade_retencao_tecnico'):
                            import importlib
                            importlib.reload(db_manager)

                        resumo_prod = db_manager.get_resumo_produtividade_retencao_tecnico(
                            resp_d1,
                            data_inicio=d1_inicio.strftime('%Y-%m-%d'),
                            data_fim=d1_fim.strftime('%Y-%m-%d'),
                            df_perf=df_perf
                        )
                        if 'media_novas' not in resumo_prod:
                            import importlib
                            importlib.reload(db_manager)
                            resumo_prod = db_manager.get_resumo_produtividade_retencao_tecnico(
                                resp_d1,
                                data_inicio=d1_inicio.strftime('%Y-%m-%d'),
                                data_fim=d1_fim.strftime('%Y-%m-%d'),
                                df_perf=df_perf
                            )

                        st.markdown("##### Produtividade Média")
                        if not resumo_prod.get('tem_dados_marco_zero') and resumo_prod.get('qtd_atual_retidas_total', 0) == 0:
                            st.info("Selecione um período com dias úteis a partir de 26/10/2026 para visualizar a comparação de médias CONDIS vs. retenção.")
                        else:
                            col_k0, col_k1, col_k2, col_k3 = st.columns(4)
                            with col_k0:
                                st.metric(
                                    "Média Aprovadas / dia útil",
                                    f"{resumo_prod.get('media_novas', 0.0):.1f}",
                                    help=f"{resumo_prod.get('total_novas', 0)} aprovadas em {resumo_prod['dias_uteis']} dias úteis (≥ 26/10/2026)"
                                )
                            with col_k1:
                                st.metric(
                                    "Média Enviadas ao CONDIS / dia útil",
                                    f"{resumo_prod['media_condis']:.1f}",
                                    help=f"{resumo_prod['total_condis']} envios em {resumo_prod['dias_uteis']} dias úteis (≥ 26/10/2026)"
                                )
                            with col_k2:
                                estoque_medio_total = resumo_prod['media_em_elaboracao'] + resumo_prod['media_elaboradas']
                                st.metric(
                                    "Estoque Médio Retido / dia útil",
                                    f"{estoque_medio_total:.1f}",
                                    help=f"Em Elaboração: {resumo_prod['media_em_elaboracao']:.1f}/d.u. | Elaboradas/Em Análise: {resumo_prod['media_elaboradas']:.1f}/d.u."
                                )
                            with col_k3:
                                st.metric(
                                    "Média de Dias Retidos (Em Elab. + Elab.)",
                                    f"{resumo_prod['media_dias_uteis_retencao_geral']:.1f} d.u.",
                                    help=f"{resumo_prod['media_dias_corridos_retencao_geral']:.1f} dias corridos · {resumo_prod['qtd_atual_retidas_total']} solicitações ativas hoje"
                                )

                            import plotly.graph_objects as go
                            fig_prod_ret = go.Figure()

                            fig_prod_ret.add_trace(go.Bar(
                                x=['Aprovadas no dia', 'Enviadas ao CONDIS'],
                                y=[resumo_prod.get('media_novas', 0.0), resumo_prod['media_condis']],
                                name='Fluxo Médio: Aprovadas / CONDIS (/dia útil)',
                                marker_color=['#3b82f6', '#10b981'],
                                text=[f"{resumo_prod.get('media_novas', 0.0):.1f}", f"{resumo_prod['media_condis']:.1f}"],
                                textposition='outside',
                                customdata=[[resumo_prod.get('total_novas', 0)], [resumo_prod['total_condis']]],
                                hovertemplate=(
                                    '<b>%{x}</b><br>Média: %{y:.2f} / dia útil<br>'
                                    f"Total no período: %{{customdata[0]}} ({resumo_prod['dias_uteis']} d.u.)<extra></extra>"
                                )
                            ))

                            fig_prod_ret.add_trace(go.Bar(
                                x=['Em Elaboração', 'Elaboradas / Em Análise'],
                                y=[resumo_prod['media_em_elaboracao'], resumo_prod['media_elaboradas']],
                                name='Estoque Médio Retido (/dia útil)',
                                marker_color=['#eab308', '#f97316'],
                                text=[f"{resumo_prod['media_em_elaboracao']:.1f}", f"{resumo_prod['media_elaboradas']:.1f}"],
                                textposition='outside',
                                customdata=[[resumo_prod['qtd_atual_em_elaboracao']], [resumo_prod['qtd_atual_elaboradas']]],
                                hovertemplate='<b>%{x}</b><br>Estoque médio: %{y:.2f} / dia útil<br>Ativas hoje: %{customdata[0]}<extra></extra>'
                            ))

                            max_bar = max([
                                resumo_prod.get('media_novas', 0.0),
                                resumo_prod['media_condis'],
                                resumo_prod['media_em_elaboracao'],
                                resumo_prod['media_elaboradas'],
                                1.0
                            ])

                            fig_prod_ret.update_layout(
                                barmode='stack',
                                xaxis=dict(
                                    type='category',
                                    categoryorder='array',
                                    categoryarray=['Aprovadas no dia', 'Enviadas ao CONDIS', 'Em Elaboração', 'Elaboradas / Em Análise']
                                ),
                                yaxis=dict(
                                    title='Média de Manobras / Dia Útil',
                                    rangemode='tozero',
                                    range=[0, max_bar * 1.28]
                                ),
                                showlegend=False,
                                margin=dict(l=10, r=10, t=25, b=20),
                                height=360
                            )

                            st.plotly_chart(
                                fig_prod_ret,
                                use_container_width=True,
                                key=f"prod_retencao_{resp_d1}",
                                config={"displaylogo": False}
                            )

                            st.caption(
                                f"Médias calculadas sobre {resumo_prod['dias_uteis']} dia(s) útil(eis) a partir de 26/10/2026. "
                                "A linha vermelha indica o tempo médio atual (em dias úteis) das solicitações paradas em cada estágio hoje."
                            )

                            if not resumo_prod['detalhes_retencao'].empty:
                                with st.expander(f"📋 Solicitações Ativas Retidas ({resumo_prod['qtd_atual_retidas_total']})", expanded=False):
                                    st.dataframe(resumo_prod['detalhes_retencao'], hide_index=True, use_container_width=True)
                        
                    # --- Gráfico 4: Fluxo Diário de Demandas (Novas x Tratadas) ---
                    st.markdown("---")
                    # --- Seção: Análise de Demanda ---
                    st.markdown("---")
                    st.subheader("Análise de Demanda")

                    regiao_sel = rel_reg
                    resp_sel = rel_resp
                    datas_fluxo = datas_perf_dem

                    if len(datas_fluxo) == 2:
                        flx_inicio, flx_fim = datas_fluxo
                        df_fluxo = db_manager.get_fluxo_diario_novas_tratadas(
                            data_inicio=flx_inicio.strftime('%Y-%m-%d'),
                            data_fim=flx_fim.strftime('%Y-%m-%d'),
                            regiao=regiao_sel,
                            responsavel=resp_sel
                        )
                        
                        if not df_fluxo.empty:
                            df_fluxo['Data_Exibicao'] = pd.to_datetime(df_fluxo['Data']).dt.strftime('%d/%m/%Y')
                            
                            tot_novas = int(df_fluxo['Novas'].sum())
                            tot_tratadas = int(df_fluxo['Tratadas'].sum())
                            saldo = tot_novas - tot_tratadas
                            
                            # 2. CARDS KPI no formato Totais Gerais + Neon para Saldo do Período
                            st.markdown("<br>", unsafe_allow_html=True)
                            kpi1, kpi2, kpi3 = st.columns(3)
                            with kpi1:
                                premium_metric_card("Novas no Período", f"{tot_novas:,}".replace(",", "."), icon_name="people", color="#3b82f6")
                            with kpi2:
                                premium_metric_card("Enviadas ao Condis no Período", f"{tot_tratadas:,}".replace(",", "."), icon_name="tick", color="#34d399")
                            with kpi3:
                                # Card Saldo com Borda Neon utilizando a mesma estrutura padronizada dos demais cards
                                neon_color = "#ef4444" if saldo > 0 else "#10b981"
                                sign_str = f"+{saldo:,}".replace(",", ".") if saldo > 0 else f"{saldo:,}".replace(",", ".")
                                premium_metric_card("Saldo do Período", sign_str, icon_name="flash", neon_glow=True, neon_color=neon_color)
                            
                            # 3. Gráfico de Barras Agrupadas
                            st.markdown("<br>", unsafe_allow_html=True)
                            if 'Reprovadas' not in df_fluxo.columns:
                                df_fluxo['Reprovadas'] = 0
                            df_melted = df_fluxo.rename(columns={
                                'Tratadas': 'Enviadas ao Condis',
                                'Reprovadas': 'Reprovadas/Canceladas'
                            }).melt(
                                id_vars=['Data_Exibicao'],
                                value_vars=['Novas', 'Enviadas ao Condis', 'Reprovadas/Canceladas'],
                                var_name='Tipo',
                                value_name='Quantidade'
                            )
                            
                            fig_fluxo = px.bar(
                                df_melted,
                                x='Data_Exibicao',
                                y='Quantidade',
                                color='Tipo',
                                barmode='group',
                                text='Quantidade',
                                color_discrete_map={
                                    'Novas': '#3b82f6',
                                    'Enviadas ao Condis': '#10b981',
                                    'Reprovadas/Canceladas': '#f97316'
                                },
                                title=f"Fluxo de Manobras ({regiao_sel} | {resp_sel})"
                            )
                            fig_fluxo.update_traces(textposition='outside')
                            fig_fluxo.update_layout(
                                xaxis_title="Data",
                                yaxis_title="Quantidade de Manobras",
                                yaxis_tickformat="d",
                                legend_title_text="Tipo de Demanda",
                                hovermode='x unified',
                                margin=dict(l=10, r=10, t=40, b=10),
                                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                                paper_bgcolor="rgba(0,0,0,0)",
                                plot_bgcolor="rgba(0,0,0,0)"
                            )
                            fig_fluxo.update_xaxes(type='category')
                            st.plotly_chart(fig_fluxo, use_container_width=True)

                            # 4. Gráficos de RANK (Rank das Demandas Elevadas & Rank das Demandas Controladas)
                            df_rank_saldo = db_manager.get_rank_saldo_regioes(
                                data_inicio=flx_inicio.strftime('%Y-%m-%d'),
                                data_fim=flx_fim.strftime('%Y-%m-%d'),
                                responsavel=resp_sel
                            )
                            
                            if not df_rank_saldo.empty:
                                col_rk1, col_rk2 = st.columns(2)
                                with col_rk1:
                                    # RANK 1: Rank das Demandas Elevadas (Saldo > 0)
                                    df_rank_piores = df_rank_saldo[df_rank_saldo['Saldo'] > 0].sort_values(by=['Saldo', 'Novas'], ascending=[False, False]).copy()
                                
                                    st.markdown("<br>", unsafe_allow_html=True)
                                    st.markdown("#### Rank das Demandas Elevadas")
                                
                                    if not df_rank_piores.empty:
                                        df_rank_piores['Texto_Barra'] = df_rank_piores['Saldo'].apply(lambda x: f"+{x}")
                                        fig_rank_p = px.bar(
                                            df_rank_piores,
                                            x='Regiao',
                                            y='Saldo',
                                            text='Texto_Barra',
                                            color='Saldo',
                                            color_continuous_scale=['#f59e0b', '#ef4444'],
                                            title=f"Rank das Demandas Elevadas ({flx_inicio.strftime('%d/%m/%Y')} a {flx_fim.strftime('%d/%m/%Y')})"
                                        )
                                        fig_rank_p.update_traces(textposition='outside')
                                    
                                        # Ajusta a largura das barras se houver poucas categorias (1 ou 2)
                                        n_p = len(df_rank_piores)
                                        if n_p == 1:
                                            fig_rank_p.update_traces(width=0.20)
                                        elif n_p == 2:
                                            fig_rank_p.update_traces(width=0.35)
                                        elif n_p == 3:
                                            fig_rank_p.update_traces(width=0.45)
                                        
                                        fig_rank_p.update_layout(
                                            xaxis_title="Região",
                                            yaxis_title="Saldo de Manobras (Novas - Enviadas ao Condis)",
                                            yaxis_tickformat="d",
                                            showlegend=False,
                                            coloraxis_showscale=False,
                                            margin=dict(l=10, r=10, t=40, b=10),
                                            paper_bgcolor="rgba(0,0,0,0)",
                                            plot_bgcolor="rgba(0,0,0,0)"
                                        )
                                        fig_rank_p.update_xaxes(type='category')
                                        st.plotly_chart(fig_rank_p, use_container_width=True)
                                    else:
                                        st.info("Nenhuma região com demandas elevadas (saldo positivo) no período selecionado.")

                                with col_rk2:
                                    # RANK 2: Rank das Demandas Controladas (Saldo <= 0)
                                    df_rank_melhores = df_rank_saldo[df_rank_saldo['Saldo'] <= 0].sort_values(by=['Saldo', 'Novas'], ascending=[True, True]).copy()
                                
                                    st.markdown("<br>", unsafe_allow_html=True)
                                    st.markdown("#### Rank das Demandas Controladas")
                                
                                    if not df_rank_melhores.empty:
                                        df_rank_melhores['Texto_Barra'] = df_rank_melhores['Saldo'].astype(str)
                                        fig_rank_m = px.bar(
                                            df_rank_melhores,
                                            x='Regiao',
                                            y='Saldo',
                                            text='Texto_Barra',
                                            color='Saldo',
                                            color_continuous_scale=['#10b981', '#38bdf8', '#94a3b8'],
                                            title=f"Rank das Demandas Controladas ({flx_inicio.strftime('%d/%m/%Y')} a {flx_fim.strftime('%d/%m/%Y')})"
                                        )
                                        fig_rank_m.update_traces(textposition='outside')
                                    
                                        # Ajusta a largura das barras se houver poucas categorias (1 ou 2)
                                        n_m = len(df_rank_melhores)
                                        if n_m == 1:
                                            fig_rank_m.update_traces(width=0.20)
                                        elif n_m == 2:
                                            fig_rank_m.update_traces(width=0.35)
                                        elif n_m == 3:
                                            fig_rank_m.update_traces(width=0.45)

                                        fig_rank_m.update_layout(
                                            xaxis_title="Região",
                                            yaxis_title="Saldo de Manobras (Novas - Enviadas ao Condis)",
                                            yaxis_tickformat="d",
                                            showlegend=False,
                                            coloraxis_showscale=False,
                                            margin=dict(l=10, r=10, t=40, b=10),
                                            paper_bgcolor="rgba(0,0,0,0)",
                                            plot_bgcolor="rgba(0,0,0,0)"
                                        )
                                        fig_rank_m.update_xaxes(type='category')
                                        st.plotly_chart(fig_rank_m, use_container_width=True)
                                    else:
                                        st.info("Nenhuma região com demandas controladas (saldo neutro ou negativo) no período selecionado.")
                            else:
                                st.info("Nenhum dado de saldo por região para os filtros selecionados.")
                        else:
                            st.info("Nenhum dado de fluxo encontrado para os filtros selecionados.")

                    # --- Seção 5: Retrato de Transição de Regiões (Handover Snapshot) ---
                    st.markdown("---")
                    st.subheader("📸 Relatório das Transição de Regiões")
                    st.caption("Consulte o retrato congelado do passivo de uma região no momento exato da troca de responsabilidade entre técnicos.")

                    df_trans = db_manager.get_historico_transicoes()
                    
                    if not df_trans.empty:
                        col_t_filter, col_t_content = st.columns([1, 7])
                        
                        with col_t_filter:
                            st.markdown("#### Filtros Handover")
                            regioes_trans = ["Todas (Visão Global)"] + sorted(df_trans['sigla_regiao'].unique().tolist())
                            reg_handover_sel = st.selectbox("Selecione a Região:", options=regioes_trans, key="handover_regiao")
                            
                            todos_resp = sorted([u for u in pd.concat([df_trans['nome_anterior'], df_trans['nome_novo']]).dropna().unique().tolist() if u != 'Não Atribuído'])
                            responsaveis_trans = ["Todos"] + todos_resp
                            resp_handover_sel = st.selectbox("Selecione o Responsável:", options=responsaveis_trans, key="handover_resp")
                            
                            df_trans_filtered = df_trans.copy()
                            if reg_handover_sel != "Todas (Visão Global)":
                                df_trans_filtered = df_trans_filtered[df_trans_filtered['sigla_regiao'] == reg_handover_sel]
                                
                            if resp_handover_sel != "Todos":
                                df_trans_filtered = df_trans_filtered[(df_trans_filtered['nome_anterior'] == resp_handover_sel) | (df_trans_filtered['nome_novo'] == resp_handover_sel)]

                        with col_t_content:
                            st.markdown(f"##### Registros de Transição Encontrados: **{len(df_trans_filtered)}**")
                            
                            # Tabela de Histórico de Transições com Detalhamento de Herdadas
                            df_trans_display = df_trans_filtered.copy()
                            df_trans_display['data_transicao_dt'] = pd.to_datetime(df_trans_display['data_transicao'])
                            df_trans_display = df_trans_display.sort_values(by=['data_transicao_dt', 'id'], ascending=[False, False])
                            
                            # Garante existência das novas colunas de detecção de herdadas
                            for col_def in ['aprovadas_herdadas', 'atrasadas_herdadas', 'du8_herdadas', 'du9_herdadas', 'du10_herdadas', 'du11_herdadas']:
                                if col_def not in df_trans_display.columns:
                                    df_trans_display[col_def] = 0
                                else:
                                    df_trans_display[col_def] = df_trans_display[col_def].fillna(0).astype(int)
                                    
                            st.dataframe(
                                df_trans_display[['data_transicao_dt', 'sigla_regiao', 'nome_anterior', 'nome_novo', 'aprovadas_herdadas', 'atrasadas_herdadas', 'du8_herdadas', 'du9_herdadas', 'du10_herdadas', 'du11_herdadas', 'total_pendentes']],
                                use_container_width=True,
                                hide_index=True,
                                column_config={
                                    "data_transicao_dt": st.column_config.DatetimeColumn("Data / Hora da Troca", format="DD/MM/YYYY HH:mm"),
                                    "sigla_regiao": st.column_config.TextColumn("Região"),
                                    "nome_anterior": st.column_config.TextColumn("Técnico Anterior"),
                                    "nome_novo": st.column_config.TextColumn("Novo Técnico"),
                                    "aprovadas_herdadas": st.column_config.NumberColumn("Aprovadas Herdadas"),
                                    "atrasadas_herdadas": st.column_config.NumberColumn("Atrasadas Herdadas"),
                                    "du8_herdadas": st.column_config.NumberColumn("8 Dias Úteis"),
                                    "du9_herdadas": st.column_config.NumberColumn("9 Dias Úteis"),
                                    "du10_herdadas": st.column_config.NumberColumn("10 Dias Úteis"),
                                    "du11_herdadas": st.column_config.NumberColumn("11 Dias Úteis"),
                                    "total_pendentes": st.column_config.NumberColumn("Total Geral Região")
                                }
                            )

                            # Comparativo com o Estado Atual da Região no Live Dataset
                            if len(df_trans_filtered) > 0:
                                ultima_troca = df_trans_filtered.iloc[0]
                                sigla_u = ultima_troca['sigla_regiao']
                                
                                # Busca estado atual no live dataset
                                df_reg_atual = df[df[col_regiao].astype(str).str.strip().str[:2].str.upper() == sigla_u] if df is not None else pd.DataFrame()
                                total_atual = len(df_reg_atual)
                                
                                st.markdown(f"#### 📊 Comparativo da Última Transição (Região **{sigla_u}**)")
                                st.caption(f"Troca realizada em {pd.to_datetime(ultima_troca['data_transicao']).strftime('%d/%m/%Y %H:%M')}: De **{ultima_troca['nome_anterior']}** ➔ **{ultima_troca['nome_novo']}**")
                                st.caption("🔒 *Nota de Trava:* Solicitações 'Em Elaboração' permanecem travadas com o técnico de origem. O novo técnico herda as manobras **Aprovadas** da região.")
                                
                                k1, k2, k3 = st.columns(3)
                                with k1:
                                    st.metric("📦 Aprovadas Herdadas", f"{ultima_troca.get('aprovadas_herdadas', 0)} manobras")
                                with k2:
                                    st.metric("🚨 Atrasadas Herdadas", f"{ultima_troca.get('atrasadas_herdadas', 0)} manobras")
                                with k3:
                                    st.metric("📅 Prazos (8D / 9D / 10D / 11D)", f"{ultima_troca.get('du8_herdadas',0)} | {ultima_troca.get('du9_herdadas',0)} | {ultima_troca.get('du10_herdadas',0)} | {ultima_troca.get('du11_herdadas',0)}")
                            
                            # Opção de exclusão para administradores caso ocorra algum registro indevido
                            if st.session_state.get("user_nivel") == "ADM":
                                with st.expander("🛠️ Gerenciar / Excluir Registro de Transição (ADM)"):
                                    opcoes_excluir = {
                                        f"ID {r['id']} - Região {r['sigla_regiao']} ({r['nome_anterior']} ➔ {r['nome_novo']} em {pd.to_datetime(r['data_transicao']).strftime('%d/%m/%Y %H:%M')})": r['id']
                                        for _, r in df_trans_filtered.iterrows()
                                    }
                                    if opcoes_excluir:
                                        trans_sel_label = st.selectbox("Selecione o registro para remover:", options=list(opcoes_excluir.keys()), key="sb_delete_handover")
                                        if st.button("🗑️ Confirmar Exclusão do Registro", key="btn_confirm_del_handover", type="primary"):
                                            id_del = opcoes_excluir[trans_sel_label]
                                            if db_manager.deletar_transicao_regiao(id_del):
                                                st.success("Registro de transição excluído com sucesso!")
                                                st.rerun()
                    else:
                        st.info("Nenhuma transição de região foi registrada ainda. As trocas efetuadas no painel de configurações gravarão automaticamente o retrato da transição.")
                        
                else:
                    st.info("Nenhum evento de produtividade registrado no histórico.")
            except Exception as e:
                import traceback
                error_trace = traceback.format_exc()
                print(f"ERRO CRÍTICO EM CARREGAR EVENTOS:\n{error_trace}")
                st.error(f"Não foi possível carregar eventos: {e}\n\nDetalhes no console.")
            finally:
                if conn_app:
                    try:
                        conn_app.close()
                    except Exception:
                        pass



    # --- ABA 4: CONFIGURAÇÕES (Modularizado) ---
    if chosen_tab == "⚙️ Configurações":
        with st.container():
            render_tab_config()



else:
    st.error("⚠️ **Não foi possível conectar ao banco de dados na rede corporativa.**")
    st.info("""
    **Orientações para acesso em Home Office:**
    1. Certifique-se de que o seu computador está conectado à **VPN da Cemig**.
    2. Caso tenha acabado de conectar à VPN, aguarde alguns segundos para o Windows reconhecer o servidor.
    3. Clique no botão abaixo para restabelecer a conexão com a base de dados oficial.
    """)
    
    col_rec1, col_rec2, _ = st.columns([1.6, 1.6, 3])
    with col_rec1:
        if st.button("🔄 Tentar Reconectar Agora", type="primary", use_container_width=True):
            st.rerun()
    with col_rec2:
        if os.path.exists("extrator_demanda.py") and db_manager.is_server_mode():
            if st.button("Executar Extrator Servidor", use_container_width=True):
                import subprocess
                import sys
                try:
                    with st.spinner('Executando extrator no servidor...'):
                        subprocess.run([sys.executable, "extrator_demanda.py"], check=True)
                    st.success("Extração finalizada com sucesso!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Erro ao executar extrator: {e}")

# --- AUTO REFRESH SILENCIOSO (Sincronização Periódica de Dados) ---
# Aumentado para 10 minutos para evitar que a aba do usuário seja resetada constantemente
st_autorefresh(interval=600000, key="datarefresh")
