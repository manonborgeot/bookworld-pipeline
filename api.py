"""API REST BookWorld : exposition des ventes agrégées par pays."""
import os
import sqlite3
import pandas as pd
import secrets
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Security
from fastapi.security import APIKeyHeader
from pathlib import Path

                                
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
API_TOKEN = os.getenv("BOOKWORLD_API_TOKEN")
FINAL_DB = BASE_DIR / "bookworld_final.db"

app = FastAPI(title="BookWorld API")

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def verify_token(api_key: str = Security(api_key_header)):
    """Vérifie que la requête présente le bon token dans l'en-tête X-API-Key."""
    if API_TOKEN is None:
        raise HTTPException(status_code=500, detail="Token de l'API non configuré (fichier .env)")
    if api_key is None or not secrets.compare_digest(api_key, API_TOKEN):
        raise HTTPException(status_code=401, detail="Token invalide ou manquant")

@app.get("/health")
def health():
    """Indique si l'API fonctionne et si la base finale est lisible."""
    try:
        conn = sqlite3.connect(FINAL_DB.as_uri() + "?mode=ro", uri=True)
        try:
            nb_pays = conn.execute("SELECT COUNT(*) FROM sales_by_country").fetchone()[0]
        finally:
            conn.close()
    except sqlite3.Error:
        raise HTTPException(status_code=503, detail="Base finale illisible : relancer pipeline.py")
    if nb_pays == 0:
        raise HTTPException(status_code=503, detail="Base finale vide : relancer pipeline.py")
    return {"status": "ok", "database": "disponible", "countries": nb_pays}

@app.get("/sales-by-country", dependencies=[Depends(verify_token)])
def sales_by_country():
    """Renvoie les ventes agrégées par pays."""
    # 1. vérifier que la base existe
    if not os.path.exists(FINAL_DB):
        raise HTTPException(status_code=503, detail="Base finale introuvable : lancer d'abord pipeline.py")
    # 2. ouvrir la connexion, lire la table, fermer la connexion
    conn = sqlite3.connect(FINAL_DB)
    
    query = """
    SELECT 
    country_code,
    country_name,
    total_orders,
    total_quantity,
    total_revenue_gbp,
    total_revenue_eur,
    total_gross_revenue_gbp,
    total_gross_revenue_eur 
    FROM sales_by_country 
    ORDER BY total_revenue_eur DESC
    """
    try:
        df = pd.read_sql(query, conn)
    finally:
        conn.close()

    # 3. renvoyer les données
    return df.to_dict(orient="records")