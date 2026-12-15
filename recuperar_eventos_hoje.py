r"""
Recupera eventos diários (NOVA, INICIADA, TRATADA) e fila_conciliacao
reprocessando os snapshots consecutivos salvos em demanda_historico.

Uso no servidor:
    .\python\python.exe recuperar_eventos_hoje.py
    .\python\python.exe recuperar_eventos_hoje.py --data 2026-12-11
"""

import argparse
import os
import shutil
import sys
from datetime import datetime

import pandas as pd


def main():
    parser = argparse.ArgumentParser(description="Reprocessa eventos diários a partir de demanda_historico.")
    parser.add_argument("--data", default=None, help="Data alvo YYYY-MM-DD (padrão: hoje)")
    parser.add_argument("--dry-run", action="store_true", help="Apenas exibe os snapshots encontrados sem gravar no banco.")
    args = parser.parse_args()

    base_dir = os.path.dirname(os.path.abspath(__file__))
    if os.path.exists(os.path.join(base_dir, "ccp_app.db")) and os.path.exists(os.path.join(base_dir, "ccp_data.db")):
        os.environ.setdefault("CCP_SERVER_MODE", "1")

    import db_manager

    target_date = args.data or db_manager.get_agora_br().strftime("%Y-%m-%d")
    print(f"[RECUPERAÇÃO] Data alvo: {target_date}")
    print(f"[RECUPERAÇÃO] Modo servidor: {db_manager.is_server_mode()}")
    print(f"[RECUPERAÇÃO] ccp_data.db: {db_manager.get_data_db_path()}")
    print(f"[RECUPERAÇÃO] ccp_app.db:  {db_manager.get_app_db_path()}")

    conn_read = db_manager.get_connection_read()
    try:
        cur = conn_read.cursor()
        cur.execute(
            "SELECT MAX(substr(Data_Extracao, 1, 19)) FROM demanda_historico WHERE date(Data_Extracao) < ?",
            (target_date,),
        )
        row_prev = cur.fetchone()
        prev_ts = row_prev[0] if row_prev and row_prev[0] else None

        query_start = prev_ts if prev_ts else f"{target_date} 00:00:00"
        df_hist = pd.read_sql(
            "SELECT * FROM demanda_historico WHERE substr(Data_Extracao, 1, 19) >= ? AND date(Data_Extracao) <= ?",
            conn_read,
            params=[query_start, target_date],
        )
    finally:
        conn_read.close()

    if df_hist.empty:
        print("[RECUPERAÇÃO] Nenhum snapshot encontrado em demanda_historico para o período.")
        sys.exit(0)

    df_hist["_ts"] = df_hist["Data_Extracao"].astype(str).str.slice(0, 19)
    timestamps = sorted(df_hist["_ts"].unique())
    target_timestamps = [t for t in timestamps if t.startswith(target_date)]
    print(f"[RECUPERAÇÃO] Snapshots do dia {target_date}: {len(target_timestamps)} (baseline anterior: {prev_ts or 'nenhum'})")

    if not target_timestamps:
        sys.exit(0)

    if args.dry_run:
        print("[DRY-RUN] Nenhuma alteração gravada no banco.")
        sys.exit(0)

    orig_get_agora = db_manager.get_agora_br
    try:
        for i in range(len(timestamps) - 1):
            ts_ant = timestamps[i]
            ts_nov = timestamps[i + 1]
            if not ts_nov.startswith(target_date):
                continue

            df_ant = df_hist[df_hist["_ts"] == ts_ant].drop(columns=["_ts"]).copy()
            df_nov = df_hist[df_hist["_ts"] == ts_nov].drop(columns=["_ts"]).copy()
            dt_nov = datetime.strptime(ts_nov, "%Y-%m-%d %H:%M:%S")

            db_manager.get_agora_br = lambda dt=dt_nov: dt
            db_manager.registrar_eventos_diarios(df_ant, df_nov)
    finally:
        db_manager.get_agora_br = orig_get_agora

    conn_app = db_manager.get_connection_config()
    try:
        cur_app = conn_app.cursor()
        cur_app.execute(
            "SELECT tipo_evento, COUNT(*) FROM eventos_diarios WHERE date(data_evento) = ? GROUP BY tipo_evento",
            (target_date,),
        )
        resumo = cur_app.fetchall()
    finally:
        conn_app.close()

    print(f"[RECUPERAÇÃO] Eventos gravados em {target_date}: {resumo}")

    if db_manager.is_server_mode() and db_manager.REDE_APP_PATH and os.path.exists(os.path.dirname(db_manager.REDE_APP_PATH)):
        local_app = os.path.join(base_dir, db_manager.DB_APP_NAME)
        if os.path.exists(local_app):
            tmp_rede = db_manager.REDE_APP_PATH + ".tmp"
            shutil.copy2(local_app, tmp_rede)
            try:
                os.replace(tmp_rede, db_manager.REDE_APP_PATH)
            except (PermissionError, OSError):
                shutil.copy2(local_app, db_manager.REDE_APP_PATH)
                if os.path.exists(tmp_rede):
                    os.remove(tmp_rede)
            print(f"[RECUPERAÇÃO] ccp_app.db publicado na rede: {db_manager.REDE_APP_PATH}")


if __name__ == "__main__":
    main()
