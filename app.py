"""Consumables Tracker — lightweight consumables market intelligence."""
import os, json, sqlite3
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from datetime import datetime

DB = os.path.join(os.path.dirname(__file__), "data", "consumables.db")
os.makedirs(os.path.dirname(DB), exist_ok=True)

app = FastAPI(title="Consumables Tracker")

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn

def init_db():
    conn = get_db()
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL UNIQUE,
        sector TEXT NOT NULL,
        market_size_bn_usd REAL,
        cagr_pct REAL,
        description TEXT,
        created_at TEXT DEFAULT (datetime('now'))
    );
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY,
        category_id INTEGER REFERENCES categories(id),
        name TEXT NOT NULL,
        avg_weight_kg REAL,
        price_range_usd TEXT,
        market_share_pct REAL,
        notes TEXT,
        created_at TEXT DEFAULT (datetime('now'))
    );
    CREATE TABLE IF NOT EXISTS companies (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        hq_country TEXT,
        product_category TEXT,
        revenue_bn_usd REAL,
        website TEXT,
        created_at TEXT DEFAULT (datetime('now'))
    );
    CREATE TABLE IF NOT EXISTS raw_materials (
        id INTEGER PRIMARY KEY,
        company_id INTEGER REFERENCES companies(id),
        material TEXT NOT NULL,
        source_country TEXT,
        source_region TEXT,
        notes TEXT,
        created_at TEXT DEFAULT (datetime('now'))
    );
    CREATE TABLE IF NOT EXISTS sales_records (
        id INTEGER PRIMARY KEY,
        year INTEGER NOT NULL,
        category_id INTEGER REFERENCES categories(id),
        units_sold_bn REAL,
        revenue_bn_usd REAL,
        region TEXT,
        notes TEXT,
        created_at TEXT DEFAULT (datetime('now'))
    );
    """)
    conn.commit()
    conn.close()

@app.on_event("startup")
def startup():
    init_db()
    seed_data()

def seed_data():
    conn = get_db()
    # Check if already seeded
    row = conn.execute("SELECT COUNT(*) as c FROM categories").fetchone()
    if row["c"] > 0:
        conn.close()
        return

    categories = [
        ("Paper & Print", "Office", 187.0, 2.1, "Copy paper, printer cartridges, toner, labels"),
        ("Cleaning Supplies", "Household/Industrial", 365.0, 3.8, "Detergents, wipes, sanitizers, sponges"),
        ("Personal Care", "Consumer Goods", 520.0, 4.2, "Shampoo, soap, toothpaste, deodorant, razors"),
        ("Food & Beverage (packaged)", "FMCG", 9800.0, 3.5, "Snacks, beverages, coffee, tea, spices"),
        ("Pet Supplies", "Consumer Goods", 145.0, 5.8, "Food, treats, litter, grooming consumables"),
        ("Garden & Outdoor", "Horticulture", 92.0, 3.1, "Seeds, fertilizer, mulch, plant protectants"),
        ("Industrial MRO", "B2B Industrial", 420.0, 2.8, "Gloves, filters, lubricants, abrasives, tapes"),
        ("Pharma Consumables", "Healthcare", 310.0, 4.5, "OTC meds, bandages, syringes, patches"),
        ("Electronics Consumables", "Tech", 88.0, 6.2, "Batteries, cables, phone accessories, ink"),
        ("Packaging (light)", "B2B/Consumer", 210.0, 3.4, "Bags, tape, foam, labels, mailers"),
    ]
    for c in categories:
        conn.execute("INSERT INTO categories (name, sector, market_size_bn_usd, cagr_pct, description) VALUES (?,?,?,?,?)", c)

    # Products (lightweight focus)
    products = [
        (1, "Ink/Toner Cartridges", 0.05, "$15-$80", 22, "Very light, high margin"),
        (1, "Copy Paper (ream)", 2.5, "$5-$12", 35, "Heavier, volume play"),
        (2, "Disinfectant Wipes", 0.2, "$3-$8", 18, "Post-2020 boom, very light"),
        (2, "Sponges/Cloths", 0.1, "$1-$4", 12, "Extremely light"),
        (3, "Toothpaste (75ml)", 0.15, "$1-$4", 15, "Universal, light"),
        (3, "Shampoo (250ml)", 0.3, "$3-$12", 14, "Light, recurring"),
        (3, "Razor Blades (pack)", 0.05, "$5-$20", 10, "Very light, subscription model"),
        (4, "Coffee Beans (250g)", 0.25, "$5-$15", 12, "Light, high repeat"),
        (4, "Tea Bags (box 20)", 0.05, "$3-$10", 8, "Extremely light"),
        (4, "Spice Jars (50g)", 0.1, "$2-$8", 9, "Very light, global demand"),
        (5, "Pet Litter (5kg bag)", 5.0, "$8-$20", 25, "Heavy — delivery cost issue"),
        (5, "Pet Treats (200g)", 0.2, "$3-$8", 15, "Light, growing fast"),
        (5, "Pet Shampoo (300ml)", 0.3, "$4-$12", 8, "Light"),
        (6, "Seeds (packet)", 0.02, "$2-$8", 10, "Extremely light, seasonal"),
        (6, "Fertilizer (1kg)", 1.0, "$5-$15", 12, "Moderate weight"),
        (7, "Nitrile Gloves (box 100)", 0.3, "$8-$25", 20, "Light, B2B recurring"),
        (7, "Air Filters", 0.5, "$10-$40", 12, "Moderate, high margin"),
        (7, "Abrasive Discs (pack)", 0.2, "$5-$15", 8, "Light"),
        (8, "Bandages (pack 50)", 0.05, "$3-$8", 10, "Very light"),
        (8, "Pain Relief Patches", 0.03, "$5-$15", 8, "Extremely light, high margin"),
        (9, "USB-C Cables (3-pack)", 0.1, "$5-$15", 15, "Very light, tech"),
        (9, "AA/AAA Batteries (8pk)", 0.2, "$5-$12", 18, "Light, universal"),
        (10, "Packing Tape (roll)", 0.3, "$2-$5", 15, "Light, B2B"),
        (10, "Bubble Mailers (50pk)", 0.5, "$8-$20", 12, "Light for size"),
    ]
    for p in products:
        conn.execute("INSERT INTO products (category_id, name, avg_weight_kg, price_range_usd, market_share_pct, notes) VALUES (?,?,?,?,?,?)", p)

    # Companies
    companies = [
        ("3M", "USA", "Industrial MRO / Electronics", 34.5, "https://3m.com"),
        ("Unilever", "UK/NL", "Personal Care / Cleaning", 68.0, "https://unilever.com"),
        ("Procter & Gamble", "USA", "Personal Care / Household", 78.0, "https://pbg.com"),
        ("Reckitt Benckiser", "UK", "Cleaning / Pharma", 19.0, "https://reckitt.com"),
        ("Coca-Cola", "USA", "Beverage", 47.0, "https://coca-colacompany.com"),
        ("Nestlé", "Switzerland", "Food & Beverage", 92.0, "https://nestle.com"),
        ("P&G (Pet)", "USA", "Pet Supplies", 78.0, "https://pbg.com"),
        ("SC Johnson", "USA", "Cleaning / Garden", 8.2, "https://scjohnson.com"),
        ("Honeywell", "USA", "Industrial / Pharma", 35.0, "https://honeywell.com"),
        ("Bosch", "Germany", "Industrial / Auto", 66.0, "https://bosch.com"),
        ("Henkel", "Germany", "Adhesives / Care", 20.0, "https://henkel.com"),
        ("Colgate-Palmolive", "USA", "Personal Care", 19.0, "https://colgate.com"),
        ("Kimberly-Clark", "USA", "Paper / Personal Care", 19.0, "https://kimberly-clark.com"),
        ("Staples / Office Depot", "USA", "Office Supplies", 10.0, "https://staples.com"),
        ("Amazon (Basic line)", "USA", "Packaging / Electronics", 574.0, "https://amazon.com"),
    ]
    for c in companies:
        conn.execute("INSERT INTO companies (name, hq_country, product_category, revenue_bn_usd, website) VALUES (?,?,?,?,?)", c)

    # Raw materials
    raw_materials = [
        (1, "Petrochemicals (polymers)", "Saudi Arabia / USA", "Middle East / North America", "Basis for plastics, adhesives, gloves"),
        (1, "Rubber (latex/nitrile)", "Thailand / Malaysia", "Southeast Asia", "Gloves, seals"),
        (2, "Fatty Acids (palm/coconut)", "Indonesia / Malaysia", "Southeast Asia", "Surfactants in detergents"),
        (2, "Sodium Hydroxide", "China / India", "Asia", "Soap/detergent base"),
        (3, "Fatty Alcohols", "Indonesia / USA", "Mixed", "Shampoo/cream thickeners"),
        (3, "Fluoride / Calcium", "China / South Africa", "Mixed", "Toothpaste active"),
        (4, "Coffee Green Beans", "Brazil / Vietnam / Colombia", "S. America / SE Asia", "Coffee product base"),
        (4, "Tea Leaves", "China / India / Kenya", "Asia / E. Africa", "Tea product base"),
        (4, "Spices (cinnamon, pepper)", "Vietnam / India / Sri Lanka", "South/Southeast Asia", "Food seasoning"),
        (5, "Grain (barley, corn)", "USA / EU", "North America / Europe", "Pet food base"),
        (5, "Clay (bentonite)", "USA / India", "Mixed", "Cat litter base"),
        (6, "NPK Chemicals (N, P, K)", "China / Morocco / Russia", "Mixed", "Fertilizer base"),
        (6, "Peat / Coir Fiber", "Ireland / India", "Mixed", "Soil amendments"),
        (7, "Bore/Rubber", "Thailand / Malaysia", "Southeast Asia", "Gloves"),
        (7, "Filter Media (synthetic)", "China / Germany", "Asia / Europe", "Air/oil filters"),
        (8, "Medical-grade Polymers", "Germany / USA", "Europe / N. America", "Patches, syringes"),
        (8, "Adhesives (acrylate)", "Germany / Japan", "Europe / Asia", "Bandages, patches"),
        (9, "Copper / Aluminum (wire)", "Chile / Australia", "S. America / Oceania", "Cables, connectors"),
        (9, "Lithium / Zinc (batteries)", "Chile / Australia / China", "Mixed", "AA/AAA, USB-C PD"),
        (10, "PP/Poly film", "China / Saudi Arabia", "Asia / Middle East", "Tape, mailers"),
        (10, "PE Foam", "China / USA", "Asia / N. America", "Bubble wrap, foam"),
    ]
    for r in raw_materials:
        conn.execute("INSERT INTO raw_materials (company_id, material, source_country, source_region, notes) VALUES (?,?,?,?,?)", r)

    # 10-year sales data (approximate, in bn units / bn USD)
    sales = [
        # Paper & Print — declining slightly
        (2016, 1, 28.5, 142.0, "Global", ""),
        (2017, 1, 28.2, 145.0, "Global", ""),
        (2018, 1, 27.8, 148.0, "Global", ""),
        (2019, 1, 27.1, 151.0, "Global", ""),
        (2020, 1, 25.5, 138.0, "Global", "WFH shift"),
        (2021, 1, 26.8, 155.0, "Global", "rebound"),
        (2022, 1, 26.5, 162.0, "Global", "inflation"),
        (2023, 1, 26.9, 168.0, "Global", ""),
        (2024, 1, 27.2, 174.0, "Global", ""),
        (2025, 1, 27.5, 180.0, "Global", ""),
        (2026, 1, 27.8, 187.0, "Global", "est"),
        # Cleaning Supplies — strong growth post-2020
        (2016, 2, 85.0, 245.0, "Global", ""),
        (2017, 2, 87.5, 255.0, "Global", ""),
        (2018, 2, 90.0, 268.0, "Global", ""),
        (2019, 2, 93.0, 282.0, "Global", ""),
        (2020, 2, 118.0, 320.0, "Global", "pandemic spike"),
        (2021, 2, 112.0, 340.0, "Global", "post-peak"),
        (2022, 2, 108.0, 355.0, "Global", ""),
        (2023, 2, 110.0, 365.0, "Global", ""),
        (2024, 2, 112.5, 378.0, "Global", ""),
        (2025, 2, 115.0, 392.0, "Global", ""),
        (2026, 2, 117.5, 408.0, "Global", "est"),
        # Personal Care — steady
        (2016, 3, 120.0, 410.0, "Global", ""),
        (2017, 3, 122.0, 425.0, "Global", ""),
        (2018, 3, 125.0, 442.0, "Global", ""),
        (2019, 3, 128.0, 460.0, "Global", ""),
        (2020, 3, 126.0, 455.0, "Global", "dip"),
        (2021, 3, 132.0, 490.0, "Global", ""),
        (2022, 3, 135.0, 510.0, "Global", ""),
        (2023, 3, 138.0, 520.0, "Global", ""),
        (2024, 3, 141.0, 545.0, "Global", ""),
        (2025, 3, 144.0, 570.0, "Global", ""),
        (2026, 3, 147.0, 595.0, "Global", "est"),
        # Pet Supplies — booming
        (2016, 5, 12.0, 98.0, "Global", ""),
        (2017, 5, 12.5, 104.0, "Global", ""),
        (2018, 5, 13.0, 112.0, "Global", ""),
        (2019, 5, 13.8, 120.0, "Global", ""),
        (2020, 5, 14.5, 130.0, "Global", "pandemic pets"),
        (2021, 5, 15.2, 138.0, "Global", ""),
        (2022, 5, 15.8, 145.0, "Global", ""),
        (2023, 5, 16.5, 152.0, "Global", ""),
        (2024, 5, 17.2, 160.0, "Global", ""),
        (2025, 5, 17.9, 170.0, "Global", ""),
        (2026, 5, 18.5, 180.0, "Global", "est"),
        # Electronics Consumables — fast
        (2016, 9, 8.0, 55.0, "Global", ""),
        (2017, 9, 8.5, 60.0, "Global", ""),
        (2018, 9, 9.0, 65.0, "Global", ""),
        (2019, 9, 9.5, 70.0, "Global", ""),
        (2020, 9, 10.2, 78.0, "Global", ""),
        (2021, 9, 11.0, 85.0, "Global", ""),
        (2022, 9, 11.5, 90.0, "Global", ""),
        (2023, 9, 12.0, 95.0, "Global", ""),
        (2024, 9, 12.5, 100.0, "Global", ""),
        (2025, 9, 13.0, 105.0, "Global", ""),
        (2026, 9, 13.5, 110.0, "Global", "est"),
    ]
    for s in sales:
        conn.execute("INSERT INTO sales_records (year, category_id, units_sold_bn, revenue_bn_usd, region, notes) VALUES (?,?,?,?,?,?)", s)

    conn.commit()
    conn.close()

# --- API Routes ---

@app.get("/api/summary")
def summary():
    conn = get_db()
    cats = conn.execute("SELECT * FROM categories ORDER BY market_size_bn_usd DESC").fetchall()
    products = conn.execute("""
        SELECT p.*, c.name as cat_name, c.sector 
        FROM products p JOIN categories c ON p.category_id = c.id 
        ORDER BY p.avg_weight_kg ASC LIMIT 30
    """).fetchall()
    companies = conn.execute("SELECT * FROM companies ORDER BY revenue_bn_usd DESC").fetchall()
    raw_mats = conn.execute("""
        SELECT rm.*, co.name as company 
        FROM raw_materials rm JOIN companies co ON rm.company_id = co.id
        ORDER BY rm.source_region
    """).fetchall()
    total_records = conn.execute("SELECT COUNT(*) as c FROM sales_records").fetchone()["c"]
    conn.close()
    return {
        "categories": [dict(r) for r in cats],
        "lightest_products": [dict(r) for r in products],
        "companies": [dict(r) for r in companies],
        "raw_materials": [dict(r) for r in raw_mats],
        "total_sales_records": total_records,
        "last_updated": datetime.utcnow().isoformat() + "Z",
    }

@app.get("/api/timeline/{category_id}")
def timeline(category_id: int):
    conn = get_db()
    rows = conn.execute("SELECT * FROM sales_records WHERE category_id=? ORDER BY year", (category_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

@app.get("/api/search?q={q}")
def search(q: str):
    conn = get_db()
    rows = conn.execute("""
        SELECT p.name, p.avg_weight_kg, p.price_range_usd, c.name as cat, c.sector
        FROM products p JOIN categories c ON p.category_id=c.id
        WHERE p.name LIKE ? OR c.name LIKE ?
    """, (f"%{q}%", f"%{q}%")).fetchall()
    conn.close()
    return [dict(r) for r in rows]

@app.get("/api/health")
def health():
    return {"status": "ok", "time": datetime.utcnow().isoformat()}

# Serve frontend
app.mount("/static", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "static")), name="static")

@app.get("/")
def index():
    return FileResponse(os.path.join(os.path.dirname(__file__), "static", "index.html"))
