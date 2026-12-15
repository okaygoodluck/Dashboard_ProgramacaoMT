import streamlit as st
import pandas as pd
import db_manager
import time

@st.dialog("Editar Acesso e E-mail")
def editar_usuario_dialog(matricula, nome, nivel_atual, email_atual=""):
    st.write(f"Usuário: **{nome}** (`{matricula}`)")
    idx_niv = ["Usuario", "SubGerencial", "Gerencial", "ADM"].index(nivel_atual) if nivel_atual in ["Usuario", "SubGerencial", "Gerencial", "ADM"] else 0
    novo_nivel = st.selectbox("Nível de Acesso", options=["Usuario", "SubGerencial", "Gerencial", "ADM"], index=idx_niv)
    novo_email = st.text_input("E-mail Corporativo Cemig", value=str(email_atual or '').strip()).strip().lower()
    
    if st.button("Salvar Alterações", use_container_width=True):
        ok_niv = db_manager.alterar_nivel_usuario(matricula, novo_nivel)
        ok_mail = db_manager.atualizar_email_usuario(matricula, novo_email)
        if ok_niv and ok_mail:
            st.success(f"Dados de {nome} atualizados com sucesso!")
            time.sleep(1)
            st.rerun()
        else:
            st.error("Erro ao atualizar dados do usuário.")

def formatar_nome_exibicao(df_usuarios):
    """Gera nomes resumidos e elegantes, diferenciando homônimos (ex: GABRIEL LEA*, GABRIEL LEO*, AMANDA P*)."""
    contagem_primeiro = {}
    for _, r in df_usuarios.iterrows():
        partes = str(r['nome']).strip().split()
        if partes:
            pri = partes[0].upper()
            contagem_primeiro[pri] = contagem_primeiro.get(pri, 0) + 1
            
    # Contagem de colisão da inicial do segundo nome entre homônimos
    contagem_pri_seg_ini = {}
    for _, r in df_usuarios.iterrows():
        partes = str(r['nome']).strip().split()
        if partes:
            pri = partes[0].upper()
            if contagem_primeiro.get(pri, 0) > 1 and len(partes) > 1:
                chave_ini = (pri, partes[1][0].upper())
                contagem_pri_seg_ini[chave_ini] = contagem_pri_seg_ini.get(chave_ini, 0) + 1

    nomes = {}
    for _, r in df_usuarios.iterrows():
        mat = str(r['matricula']).strip()
        partes = str(r['nome']).strip().split()
        if not partes:
            nomes[mat] = mat
            continue
        pri = partes[0].upper()
        if contagem_primeiro.get(pri, 0) > 1 and len(partes) > 1:
            segunda_inicial = partes[1][0].upper()
            chave_ini = (pri, segunda_inicial)
            # Se houver colisão de inicial no segundo nome (ex: GABRIEL LEANDRO e GABRIEL LEONARDO)
            if contagem_pri_seg_ini.get(chave_ini, 0) > 1:
                prefixo_segundo = partes[1][:3].upper()
                nomes[mat] = f"{pri} {prefixo_segundo}*"
            else:
                nomes[mat] = f"{pri} {segunda_inicial}*"
        else:
            nomes[mat] = pri
    return nomes

def construir_map_slots(df_ativos, df_map_atual):
    """Constrói o mapeamento inicial de até 4 slots de região por técnico ativo."""
    map_slots = {}
    if df_ativos is None or df_ativos.empty:
        return map_slots

    has_map = df_map_atual is not None and not df_map_atual.empty
    matriculas_map = (
        df_map_atual['matricula'].astype(str).str.strip()
        if has_map
        else None
    )

    for _, u in df_ativos.iterrows():
        mat = str(u['matricula']).strip()
        if has_map:
            regs_u = df_map_atual[matriculas_map == mat]['sigla_regiao'].tolist()
        else:
            regs_u = []
        slots = [r for r in regs_u][:4]
        while len(slots) < 4:
            slots.append("—")
        map_slots[mat] = slots
    return map_slots


def garantir_map_slots(session_state_ref, df_ativos=None, df_map_atual=None):
    """Garante que map_slots exista em session_state, reconstruindo-o do banco se ausente."""
    map_slots = session_state_ref.get('map_slots')
    if isinstance(map_slots, dict):
        return map_slots

    if df_map_atual is None:
        df_map_atual = db_manager.get_mapeamento_regioes()
    if df_ativos is None:
        df_users = db_manager.listar_usuarios()
        if df_users is not None and not df_users.empty:
            df_ativos = df_users[~df_users['nome'].str.contains('desligado', case=False, na=False)].copy()
        else:
            df_ativos = pd.DataFrame(columns=['matricula', 'nome', 'nivel'])

    map_slots = construir_map_slots(df_ativos, df_map_atual)
    session_state_ref['map_slots'] = map_slots
    return map_slots


def aplicar_transferencia_slot(map_slots, matricula_alvo, slot_idx_alvo, nova_regiao, session_state_ref=None):
    """
    Atualiza o slot especificado e, caso nova_regiao != "—", desocupa qualquer outro slot
    (seja de outro técnico ou do mesmo técnico) que já possuía essa mesma região.
    Retorna a lista de tuplas (matricula, slot_idx) dos slots desocupados.
    """
    desocupados = []
    if nova_regiao and nova_regiao != "—":
        for mat, slots in map_slots.items():
            for idx, reg in enumerate(slots):
                if (mat != matricula_alvo or idx != slot_idx_alvo) and reg == nova_regiao:
                    map_slots[mat][idx] = "—"
                    if session_state_ref is not None:
                        session_state_ref[f"inp_slot_{mat}_{idx}"] = ""
                        session_state_ref[f"sel_slot_{mat}_{idx}"] = "—"
                    desocupados.append((mat, idx))

    if matricula_alvo not in map_slots or not isinstance(map_slots[matricula_alvo], list):
        map_slots[matricula_alvo] = ["—"] * max(4, slot_idx_alvo + 1)
    while len(map_slots[matricula_alvo]) <= slot_idx_alvo:
        map_slots[matricula_alvo].append("—")

    map_slots[matricula_alvo][slot_idx_alvo] = nova_regiao
    if session_state_ref is not None:
        session_state_ref[f"inp_slot_{matricula_alvo}_{slot_idx_alvo}"] = nova_regiao if nova_regiao != "—" else ""
        session_state_ref[f"sel_slot_{matricula_alvo}_{slot_idx_alvo}"] = nova_regiao
        
    return desocupados

def render_tab_config():
    """Renderiza a aba de configurações administrativas e escala de regiões."""
    st.header("⚙️ Configurações Administrativas")
    
    # Injeção de CSS para estilizar os cartões e os slots compactos de digitação direta
    st.markdown("""
    <style>
    /* Ajuste de padding dos containers nativos (tiras finas) */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        padding: 2px 4px !important;
        margin-bottom: 3px !important;
        border-radius: 5px !important;
    }
    
    /* Compactação limpa e centralização dos inputs de slot (sem dropdown) */
    div[data-testid="stTextInput"]:has(input[placeholder="—"]) {
        margin-top: 0px !important;
        margin-bottom: 0px !important;
    }
    div[data-testid="stTextInput"]:has(input[placeholder="—"]) div[data-baseweb="input"],
    div[data-testid="stTextInput"]:has(input[placeholder="—"]) div[data-baseweb="base-input"] {
        min-height: 28px !important;
        height: 28px !important;
        border-radius: 6px !important;
        padding: 0 !important;
        background-color: #1e293b !important;
        border: 1px solid #475569 !important;
    }
    div[data-testid="stTextInput"]:has(input[placeholder="—"]) input {
        height: 28px !important;
        min-height: 28px !important;
        padding: 0px 2px !important;
        background-color: #1e293b !important;
        color: #ffffff !important;
        font-weight: 800 !important;
        font-size: 0.85rem !important;
        text-align: center !important;
        text-transform: uppercase !important;
        border: none !important;
    }
    div[data-testid="stTextInput"]:has(input[placeholder="—"]) input::placeholder {
        color: #64748b !important;
        font-weight: 700 !important;
        text-align: center !important;
    }
    div[data-testid="stTextInput"]:has(input[placeholder="—"]) input:focus {
        background-color: #0f172a !important;
        color: #38bdf8 !important;
    }
    div[data-testid="stTextInput"]:has(input[placeholder="—"]) div[data-baseweb="input"]:focus-within {
        border-color: #38bdf8 !important;
        box-shadow: 0 0 0 1px #38bdf8 !important;
    }
    </style>
    """, unsafe_allow_html=True)

    todas_regioes = db_manager.get_regioes_disponiveis_data()
    df_map_atual = db_manager.get_mapeamento_regioes()
    df_users = db_manager.listar_usuarios()
    
    # Filtra técnicos ativos (remove os marcados como desligados)
    if not df_users.empty:
        df_ativos = df_users[~df_users['nome'].str.contains('desligado', case=False, na=False)].copy()
        df_ativos['primeiro_nome'] = df_ativos['nome'].str.strip().str.split().str[0].str.upper()
        
        # Mapeia quantidade de regiões atribuídas no banco para priorizar quem tem região no topo
        map_qtd_reg = df_map_atual.groupby('matricula')['sigla_regiao'].count().to_dict()
        df_ativos['qtd_reg'] = df_ativos['matricula'].astype(str).str.strip().map(lambda m: map_qtd_reg.get(m, 0))
        df_ativos['tem_reg'] = df_ativos['qtd_reg'] > 0
        
        # Ordenação inteligente: Primeiro técnicos COM região, depois alfabético por primeiro nome
        df_ativos = df_ativos.sort_values(by=['tem_reg', 'primeiro_nome', 'nome'], ascending=[False, True, True]).reset_index(drop=True)
    else:
        df_ativos = pd.DataFrame(columns=['matricula', 'nome', 'nivel'])

    map_display_names = formatar_nome_exibicao(df_ativos)

    # Inicialização do estado de slots
    map_slots = garantir_map_slots(st.session_state, df_ativos=df_ativos, df_map_atual=df_map_atual)

    # Assegura que novos usuários ativos adicionados na sessão estejam presentes em map_slots
    has_map_atual = df_map_atual is not None and not df_map_atual.empty
    matriculas_map_atual = (
        df_map_atual['matricula'].astype(str).str.strip()
        if has_map_atual
        else None
    )
    for _, u in df_ativos.iterrows():
        mat = str(u['matricula']).strip()
        if mat not in map_slots:
            regs_u = df_map_atual[matriculas_map_atual == mat]['sigla_regiao'].tolist() if has_map_atual else []
            slots = [r for r in regs_u][:4]
            while len(slots) < 4:
                slots.append("—")
            map_slots[mat] = slots

    # Cálculo das regiões ocupadas e livres
    regioes_ocupadas = set()
    for mat_k, slots in map_slots.items():
        for s in slots:
            if s and s != "—":
                regioes_ocupadas.add(s)

    regioes_livres = sorted([r for r in todas_regioes if r not in regioes_ocupadas])

    # Unificação lado a lado: Esquerda (Gestão de Usuários) | Direita (Escala de Regiões)
    col_esq, col_dir = st.columns([1, 1], gap="medium")

    # =========================================================================
    # COLUNA ESQUERDA: GESTÃO DE USUÁRIOS E ACESSOS
    # =========================================================================
    with col_esq:
        st.subheader("👥 Gestão de Usuários")
        
        search_user = st.text_input("🔍 Buscar funcionário...", placeholder="Nome ou Matrícula", label_visibility="collapsed", key="search_user_tab")
        
        tab_lista, tab_novo = st.tabs(["📋 Lista Registrada", "➕ Novo Cadastro"])
        
        with tab_lista:
            if not df_users.empty:
                if search_user:
                    df_filtered = df_users[
                        df_users['nome'].str.contains(search_user, case=False, na=False) |
                        df_users['matricula'].str.contains(search_user, case=False, na=False)
                    ]
                else:
                    df_filtered = df_users

                if not df_filtered.empty:
                    with st.container(height=580):
                        for idx, row in df_filtered.iterrows():
                            with st.container(border=True):
                                col_u1, col_u2, col_u3, col_u4, col_u5 = st.columns([2.5, 1.5, 0.6, 0.6, 0.6], vertical_alignment="center")
                                
                                with col_u1:
                                    st.markdown(f"**{row['nome']}**")
                                    email_str = str(row.get('email', '')).strip()
                                    if email_str and email_str.upper() != 'DESLIGADO':
                                        st.caption(f"ID: {row['matricula']} • {email_str}")
                                    else:
                                        st.caption(f"ID: {row['matricula']}")
                                
                                with col_u2:
                                    nivel_color = "#22d3ee" if row['nivel'] == "ADM" else "#f59e0b" if row['nivel'] == "Gerencial" else "#0284c7" if row['nivel'] == "SubGerencial" else "#94a3b8"
                                    st.markdown(f'<div style="background:{nivel_color}15; color:{nivel_color}; border: 1px solid {nivel_color}40; padding: 4px 8px; border-radius: 6px; font-size: 0.75rem; font-weight: 600; text-align: center;">{row["nivel"]}</div>', unsafe_allow_html=True)
                                
                                with col_u3:
                                    if st.session_state.user_nivel == "ADM":
                                        if st.button("✏️", key=f"edit_{row['matricula']}", help="Editar Nível e E-mail"):
                                            editar_usuario_dialog(row['matricula'], row['nome'], row['nivel'], row.get('email', ''))
                                
                                with col_u4:
                                    if st.button("🔑", key=f"reset_{row['matricula']}", help="Resetar Senha para 12345"):
                                        if db_manager.resetar_senha(row['matricula']):
                                            st.toast(f"Senha de {row['nome']} resetada!")
                                            time.sleep(0.5)
                                            st.rerun()
                                
                                with col_u5:
                                    if row['matricula'] != st.session_state.user_matricula:
                                        if st.button("🗑️", key=f"del_{row['matricula']}", help="Remover Usuário"):
                                            if db_manager.deletar_usuario(row['matricula']):
                                                st.toast(f"Usuário {row['nome']} removido!")
                                                time.sleep(0.5)
                                                st.rerun()
                else:
                    st.warning("Nenhum usuário encontrado.")
            else:
                st.info("Nenhum usuário cadastrado.")

        with tab_novo:
            with st.container(border=True):
                with st.form("form_novo_usuario", clear_on_submit=True):
                    st.markdown("#### Detalhes do Novo Acesso")
                    fn_mat = st.text_input("Matrícula (ex: c000000)").strip()
                    fn_nom = st.text_input("Nome Completo").strip()
                    fn_mail = st.text_input("E-mail Corporativo (ex: nome.sobrenome@cemig.com.br)").strip()
                    fn_niv = st.selectbox("Nível de Acesso", options=["Usuario", "SubGerencial", "Gerencial", "ADM"])
                    
                    if st.form_submit_button("✨ Criar Usuário Vanguard"):
                        if fn_mat and fn_nom:
                            if db_manager.criar_usuario(fn_mat, fn_nom, fn_niv, fn_mail):
                                st.success("Sucesso! Senha inicial: 12345")
                                time.sleep(1)
                                st.rerun()
                            else:
                                st.error("Erro ao criar. Verifique se a matrícula já existe.")
                        else:
                            st.warning("Preencha Nome e Matrícula.")

    # =========================================================================
    # COLUNA DIREITA: ESCALA DE REGIÕES DOS TÉCNICOS (4 SLOTS)
    # =========================================================================
    with col_dir:
        st.subheader("🗺️ Escala de Regiões (4 Slots)")

        # Barra de Ações Compacta da Escala
        c_salvar, c_reset, c_busca = st.columns([1.5, 1.2, 2.0], vertical_alignment="center")
        with c_salvar:
            btn_salvar = st.button("💾 Salvar", type="primary", use_container_width=True, help="Grava no banco de dados todas as regiões atribuídas aos 4 slots")
        with c_reset:
            btn_reset = st.button("🔄 Recarregar", use_container_width=True, help="Restaura as atribuições salvas atualmente no banco")
        with c_busca:
            busca_tec = st.text_input("🔍 Filtrar técnico...", placeholder="Filtrar técnico...", label_visibility="collapsed")

        # Status inline com alerta de regiões livres
        alerta_html = f"<span style='color: #ef4444; font-weight: 700;'>⚠️ {len(regioes_livres)} Livres ({', '.join(regioes_livres[:4])}{'...' if len(regioes_livres)>4 else ''})</span>" if regioes_livres else "<span style='color: #10b981; font-weight: 700;'>✅ 100% Atribuídas</span>"
        st.markdown(f"<div style='font-size: 0.82rem; margin-top: 3px; margin-bottom: 6px;'><b>Total:</b> {len(todas_regioes)} &nbsp;|&nbsp; <b>Atribuídas:</b> {len(regioes_ocupadas)} &nbsp;|&nbsp; {alerta_html}</div>", unsafe_allow_html=True)

        # Ações de Salvamento e Reset
        if btn_salvar:
            with st.spinner("Salvando escala de regiões no banco de dados..."):
                map_slots_atual = garantir_map_slots(st.session_state, df_ativos=df_ativos, df_map_atual=df_map_atual)
                sucesso = db_manager.salvar_escala_global(map_slots_atual)
                
                db_manager.get_mapeamento_regioes.clear()
                if sucesso:
                    st.toast("✅ Escala de regiões salva com sucesso!", icon="💾")
                    st.success("Escala de regiões salva com sucesso!")
                    time.sleep(0.8)
                    st.session_state['map_slots'] = construir_map_slots(df_ativos, db_manager.get_mapeamento_regioes())
                    for k in list(st.session_state.keys()):
                        if isinstance(k, str) and (k.startswith('sel_slot_') or k.startswith('inp_slot_')):
                            st.session_state.pop(k, None)
                    st.rerun()
                else:
                    st.error("Ocorreu um erro ao salvar algumas regiões. Verifique os logs.")

        if btn_reset:
            db_manager.get_mapeamento_regioes.clear()
            st.session_state['map_slots'] = construir_map_slots(df_ativos, db_manager.get_mapeamento_regioes())
            for k in list(st.session_state.keys()):
                if isinstance(k, str) and (k.startswith('sel_slot_') or k.startswith('inp_slot_')):
                    st.session_state.pop(k, None)
            st.rerun()

        # Filtro de busca na listagem dos técnicos
        if busca_tec:
            df_exibicao = df_ativos[
                df_ativos['nome'].str.contains(busca_tec, case=False, na=False) |
                df_ativos['matricula'].str.contains(busca_tec, case=False, na=False)
            ]
        else:
            df_exibicao = df_ativos

        # Callback para atualizar slot via digitação direta com transferência automática
        def on_slot_change(matricula, slot_idx):
            key = f"inp_slot_{matricula}_{slot_idx}"
            digitado = str(st.session_state.get(key, "")).strip().upper()
            
            # Se digitou vazio, traço ou limpou, desocupa o slot
            if not digitado or digitado in ("-", "—"):
                novo_val = "—"
                st.session_state[key] = ""
            else:
                novo_val = digitado
                st.session_state[key] = digitado

            map_slots_atual = garantir_map_slots(st.session_state)
            desocupados = aplicar_transferencia_slot(
                map_slots_atual,
                matricula,
                slot_idx,
                novo_val,
                session_state_ref=st.session_state
            )
            for mat_ant, _ in desocupados:
                nome_ant = map_display_names.get(mat_ant, mat_ant)
                st.toast(f"🔄 Região {novo_val} transferida de {nome_ant}!", icon="🔄")

        # Renderização do cartão de um técnico (Tira Fina com 4 slots de digitação direta)
        def render_cartao_tecnico(row_tec):
            mat = str(row_tec['matricula']).strip()
            nome_disp = map_display_names.get(mat, row_tec['nome'])
            nome_completo = str(row_tec['nome']).strip()
            
            with st.container(border=True):
                c_nom, c1, c2, c3, c4 = st.columns([1.3, 0.8, 0.8, 0.8, 0.8], gap="small", vertical_alignment="center")
                
                with c_nom:
                    st.markdown(
                        f"<div style='font-size: 0.78rem; font-weight: 700; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; line-height: 26px;' title='{nome_completo} ({mat})'>{nome_disp}</div>", 
                        unsafe_allow_html=True
                    )
                
                slots_cols = [c1, c2, c3, c4]
                map_slots_atual = garantir_map_slots(st.session_state, df_ativos=df_ativos, df_map_atual=df_map_atual)
                for i_slot, col_slot in enumerate(slots_cols):
                    with col_slot:
                        val_atual = map_slots_atual.get(mat, ["—", "—", "—", "—"])[i_slot]
                        val_str = val_atual if val_atual != "—" else ""
                        key_w = f"inp_slot_{mat}_{i_slot}"
                        
                        # Sincroniza se o estado ainda não foi inicializado ou foi alterado por transferência
                        if key_w not in st.session_state:
                            st.session_state[key_w] = val_str
                        elif st.session_state[key_w] != val_str:
                            st.session_state[key_w] = val_str

                        st.text_input(
                            f"Slot {i_slot+1} de {mat}",
                            key=key_w,
                            max_chars=4,
                            placeholder="—",
                            on_change=on_slot_change,
                            args=(mat, i_slot),
                            label_visibility="collapsed"
                        )

        # Divisão em 2 Colunas dentro da metade direita (2 técnicos por linha)
        if not df_exibicao.empty:
            num_cols = 2
            cols_painel = st.columns(num_cols, gap="small")
            
            tamanho_bloco = (len(df_exibicao) + num_cols - 1) // num_cols
            for i_col, col_target in enumerate(cols_painel):
                inicio = i_col * tamanho_bloco
                fim = min(inicio + tamanho_bloco, len(df_exibicao))
                if inicio < len(df_exibicao):
                    df_fatia = df_exibicao.iloc[inicio:fim]
                    with col_target:
                        for _, row in df_fatia.iterrows():
                            render_cartao_tecnico(row)
        else:
            st.info("Nenhum técnico encontrado para o filtro digitado.")

