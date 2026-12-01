import datetime
import sqlite3
import unittest
import pandas as pd
import db_manager


class TestProdutividadeRetencao(unittest.TestCase):
    def setUp(self):
        self.app_uri = "file:prod_ret_app_db?mode=memory&cache=shared"
        self.data_uri = "file:prod_ret_data_db?mode=memory&cache=shared"
        self.app_conn = sqlite3.connect(self.app_uri, uri=True)
        self.data_conn = sqlite3.connect(self.data_uri, uri=True)

        self.app_conn.execute("""
            CREATE TABLE usuarios (
                matricula TEXT PRIMARY KEY,
                nome TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                nivel TEXT NOT NULL,
                senha_provisoria INTEGER DEFAULT 1,
                email TEXT
            )
        """)
        self.app_conn.execute("""
            CREATE TABLE eventos_diarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                solicitacao TEXT NOT NULL,
                tipo_evento TEXT NOT NULL,
                regiao TEXT,
                matricula_responsavel TEXT,
                data_evento TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status_detalhado TEXT
            )
        """)
        self.app_conn.execute("""
            CREATE TABLE solicitacoes_travadas (
                solicitacao TEXT PRIMARY KEY,
                matricula TEXT NOT NULL,
                data_trava TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        self.app_conn.execute("""
            CREATE TABLE regioes_responsaveis (
                sigla_regiao TEXT PRIMARY KEY,
                matricula_responsavel TEXT
            )
        """)
        self.app_conn.execute("""
            CREATE TABLE fila_conciliacao (
                solicitacao TEXT PRIMARY KEY,
                sigla_regiao TEXT,
                matricula_responsavel TEXT,
                data_saida TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status_apurado TEXT,
                data_auditoria TIMESTAMP,
                manobra TEXT,
                usu_elaboracao TEXT
            )
        """)
        self.app_conn.execute("""
            INSERT INTO usuarios (matricula, nome, password_hash, nivel)
            VALUES ('c058106', 'Tecnico Teste', 'hash', 'USER')
        """)
        self.app_conn.commit()

        self.data_conn.execute("""
            CREATE TABLE demanda_atual (
                "Solicitação" TEXT,
                "Situação" TEXT,
                "Resp. Manobra" TEXT,
                "Ref_Regiao" TEXT
            )
        """)
        self.data_conn.commit()

        self.orig_get_config = db_manager.get_connection_config
        self.orig_get_read = db_manager.get_connection_read
        db_manager.get_connection_config = lambda *args, **kwargs: sqlite3.connect(self.app_uri, uri=True)
        db_manager.get_connection_read = lambda *args, **kwargs: sqlite3.connect(self.data_uri, uri=True)

    def tearDown(self):
        db_manager.get_connection_config = self.orig_get_config
        db_manager.get_connection_read = self.orig_get_read
        self.app_conn.close()
        self.data_conn.close()

    def test_medias_dias_uteis_exclui_fds_feriados_e_pre_marco_zero(self):
        # 2026-10-23 (sex, pré-marco zero), 2026-10-29 (qui, útil), 2026-10-30 (sex, útil),
        # 2026-10-31 (sab), 2026-11-01 (dom), 2026-11-02 (seg, feriado), 2026-11-03 (ter, útil)
        df_perf = pd.DataFrame([
            {
                'Data': '2026-10-23', 'Enviadas_Condis': 99,
                'Pendentes_Dias_Anteriores': 50, 'Pendentes_Iniciadas_Dia': 50,
                'Elaboradas_Mais_2_Dias': 50, 'Elaboradas_Hoje_Ontem': 50,
            },
            {
                'Data': '2026-10-29', 'Enviadas_Condis': 6,
                'Pendentes_Dias_Anteriores': 3, 'Pendentes_Iniciadas_Dia': 1,
                'Elaboradas_Mais_2_Dias': 2, 'Elaboradas_Hoje_Ontem': 1,
            },
            {
                'Data': '2026-10-30', 'Enviadas_Condis': 9,
                'Pendentes_Dias_Anteriores': 4, 'Pendentes_Iniciadas_Dia': 2,
                'Elaboradas_Mais_2_Dias': 1, 'Elaboradas_Hoje_Ontem': 2,
            },
            {
                'Data': '2026-10-31', 'Enviadas_Condis': 0,
                'Pendentes_Dias_Anteriores': 99, 'Pendentes_Iniciadas_Dia': 0,
                'Elaboradas_Mais_2_Dias': 99, 'Elaboradas_Hoje_Ontem': 0,
            },
            {
                'Data': '2026-11-01', 'Enviadas_Condis': 0,
                'Pendentes_Dias_Anteriores': 99, 'Pendentes_Iniciadas_Dia': 0,
                'Elaboradas_Mais_2_Dias': 99, 'Elaboradas_Hoje_Ontem': 0,
            },
            {
                'Data': '2026-11-02', 'Enviadas_Condis': 0,
                'Pendentes_Dias_Anteriores': 99, 'Pendentes_Iniciadas_Dia': 0,
                'Elaboradas_Mais_2_Dias': 99, 'Elaboradas_Hoje_Ontem': 0,
            },
            {
                'Data': '2026-11-03', 'Enviadas_Condis': 3,
                'Pendentes_Dias_Anteriores': 2, 'Pendentes_Iniciadas_Dia': 0,
                'Elaboradas_Mais_2_Dias': 0, 'Elaboradas_Hoje_Ontem': 3,
            },
        ])

        res = db_manager.get_resumo_produtividade_retencao_tecnico(
            'Tecnico Teste',
            df_perf=df_perf,
            data_ref_hoje=datetime.datetime(2026, 11, 5, 14, 0, 0)
        )

        self.assertTrue(res['tem_dados_marco_zero'])
        self.assertEqual(res['dias_uteis'], 3)
        self.assertEqual(res['total_condis'], 18)
        self.assertAlmostEqual(res['media_condis'], 6.0, places=2)
        # Em Elaboração: (4 + 6 + 2) / 3 = 4.0
        self.assertAlmostEqual(res['media_em_elaboracao'], 4.0, places=2)
        # Elaboradas: (3 + 3 + 3) / 3 = 3.0
        self.assertAlmostEqual(res['media_elaboradas'], 3.0, places=2)
        self.assertAlmostEqual(res['razao_retencao_condis'], 1.17, places=2)

    def test_retencao_ativa_em_elaboracao_e_elaboradas_dias_uteis_e_corridos(self):
        # Data de referência: quinta 2026-11-05 14:00:00 (cruzando fds 31/10-01/11 e feriado 02/11)
        # Em Elaboração:
        #   - 1001: INICIADA em 2026-10-30 14:00 (sex) -> até 2026-11-05 (qui) = 3 dias úteis (30/10, 03/11, 04/11), 6.0 corridos
        #   - 1002: APROVADA (deve ser ignorada)
        self.data_conn.execute(
            'INSERT INTO demanda_atual ("Solicitação", "Situação", "Resp. Manobra", "Ref_Regiao") VALUES (?, ?, ?, ?)',
            ('001001', 'EM ELABORAÇÃO', 'c58106', 'PN')
        )
        self.data_conn.execute(
            'INSERT INTO demanda_atual ("Solicitação", "Situação", "Resp. Manobra", "Ref_Regiao") VALUES (?, ?, ?, ?)',
            ('001002', 'APROVADA', 'c058106', 'PN')
        )
        self.data_conn.commit()

        self.app_conn.execute("""
            INSERT INTO eventos_diarios (solicitacao, tipo_evento, regiao, matricula_responsavel, data_evento)
            VALUES ('1001', 'INICIADA', 'PN', 'c058106', '2026-10-30 14:00:00')
        """)
        # Elaboradas / Em Análise:
        #   - 2001: ELABORADA desde 2026-11-03 14:00 (ter) -> até 2026-11-05 (qui) = 2 dias úteis, 2.0 corridos
        #   - 2002: EM ANÁLISE desde 2026-11-04 14:00 (qua) -> até 2026-11-05 (qui) = 1 dia útil, 1.0 corrido
        #   - 2003: ENVIADA PARA O CONDIS (terminal, deve ser ignorada)
        self.app_conn.execute("""
            INSERT INTO fila_conciliacao (solicitacao, sigla_regiao, matricula_responsavel, data_saida, status_apurado)
            VALUES ('2001', 'PN', 'c58106', '2026-11-03 14:00:00', 'ELABORADA')
        """)
        self.app_conn.execute("""
            INSERT INTO fila_conciliacao (solicitacao, sigla_regiao, matricula_responsavel, data_saida, status_apurado)
            VALUES ('2002', 'LF', 'c058106', '2026-11-04 14:00:00', 'EM ANÁLISE')
        """)
        self.app_conn.execute("""
            INSERT INTO fila_conciliacao (solicitacao, sigla_regiao, matricula_responsavel, data_saida, status_apurado)
            VALUES ('2003', 'LF', 'c058106', '2026-11-01 10:00:00', 'ENVIADA PARA O CONDIS')
        """)
        self.app_conn.commit()

        res = db_manager.get_resumo_produtividade_retencao_tecnico(
            'Tecnico Teste',
            df_perf=pd.DataFrame(),
            data_ref_hoje=datetime.datetime(2026, 11, 5, 14, 0, 0)
        )

        self.assertEqual(res['qtd_atual_em_elaboracao'], 1)
        self.assertAlmostEqual(res['media_dias_uteis_em_elaboracao'], 3.0, places=1)
        self.assertAlmostEqual(res['media_dias_corridos_em_elaboracao'], 6.0, places=1)

        self.assertEqual(res['qtd_atual_elaboradas'], 2)
        self.assertAlmostEqual(res['media_dias_uteis_elaboradas'], 1.5, places=1)
        self.assertAlmostEqual(res['media_dias_corridos_elaboradas'], 1.5, places=1)

        # Geral ponderado: (3 + 2 + 1) / 3 = 2.0 dias úteis; (6 + 2 + 1) / 3 = 3.0 corridos
        self.assertEqual(res['qtd_atual_retidas_total'], 3)
        self.assertAlmostEqual(res['media_dias_uteis_retencao_geral'], 2.0, places=1)
        self.assertAlmostEqual(res['media_dias_corridos_retencao_geral'], 3.0, places=1)

        df_det = res['detalhes_retencao']
        self.assertEqual(len(df_det), 3)
        self.assertEqual(list(df_det['Solicitação']), ['1001', '2001', '2002'])

    def test_periodo_sem_marco_zero_e_sem_retencoes(self):
        df_perf = pd.DataFrame([
            {
                'Data': '2026-10-22', 'Enviadas_Condis': 5,
                'Pendentes_Dias_Anteriores': 3, 'Pendentes_Iniciadas_Dia': 1,
                'Elaboradas_Mais_2_Dias': 0, 'Elaboradas_Hoje_Ontem': 0,
            }
        ])
        res = db_manager.get_resumo_produtividade_retencao_tecnico(
            'Tecnico Teste',
            df_perf=df_perf,
            data_ref_hoje=datetime.datetime(2026, 11, 5, 14, 0, 0)
        )
        self.assertFalse(res['tem_dados_marco_zero'])
        self.assertEqual(res['dias_uteis'], 0)
        self.assertEqual(res['media_condis'], 0.0)
        self.assertEqual(res['qtd_atual_retidas_total'], 0)
        self.assertIsNone(res['razao_retencao_condis'])
        self.assertTrue(res['detalhes_retencao'].empty)


if __name__ == '__main__':
    unittest.main()

