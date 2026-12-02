"""
E-commerce Platform Template Generator.
Generates a complete, runnable online store application:
- Product showcase & category browsing
- Interactive Shopping Cart drawer & quantity management
- Order checkout & persistent order history
- Admin product catalog management
- React 19 + Tailwind CSS frontend
"""
from typing import Any, Dict


def get_ecommerce_files(project_name: str = "Nova Market", project_plan: Dict[str, Any] = None) -> Dict[str, str]:
    files: Dict[str, str] = {}

    files[".gitignore"] = (
        "__pycache__/\n"
        "*.py[cod]\n"
        "venv/\n"
        ".env\n"
        ".pytest_cache/\n"
        "node_modules/\n"
        "dist/\n"
        "*.log\n"
        "data/\n"
    )

    files[".env.example"] = (
        f"APP_NAME={project_name}\n"
        "PORT=8010\n"
        "HOST=0.0.0.0\n"
        "SECRET_KEY=ecom-super-secret-key-32chars-min\n"
        "ALLOW_ORIGINS=http://localhost:5180,http://localhost:5173\n"
    )

    files["README.md"] = f"""# {project_name}

A responsive E-Commerce application built with **FastAPI**, **React 19**, and **Tailwind CSS**.

## Features

- **Storefront**: Browse products by category, search by title, and inspect details.
- **Shopping Cart**: Real-time cart calculation, quantity controls, and local state sync.
- **Checkout Flow**: Order placement with customer details, order confirmation, and persistent receipt storage.
- **Orders History**: Review past customer orders, delivery status, and order values.
- **Zero Configuration**: Built-in JSON document store with sample seeded inventory.

## Quick Start

```bash
python run_app.py
```
Open **http://localhost:8010** in your browser.
"""

    files["run_app.py"] = '''"""
Convenience launcher for generated E-commerce application.
"""
import sys
import subprocess
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent / "backend"

def main():
    print("=" * 60)
    print("  Starting Nova Market E-commerce Application...")
    print("  Backend API:  http://localhost:8010")
    print("  Swagger Docs: http://localhost:8010/docs")
    print("=" * 60)

    cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "app.main:app",
        "--app-dir",
        str(BACKEND_DIR),
        "--host",
        "127.0.0.1",
        "--port",
        "8010",
    ]
    try:
        subprocess.run(cmd)
    except KeyboardInterrupt:
        print("\\nShutting down application.")

if __name__ == "__main__":
    main()
'''

    # --- BACKEND ---
    files["backend/requirements.txt"] = (
        "fastapi==0.115.5\n"
        "uvicorn[standard]==0.32.1\n"
        "pydantic==2.10.2\n"
        "pydantic-settings==2.6.1\n"
        "httpx==0.28.0\n"
        "pytest==8.3.4\n"
        "pytest-asyncio==0.24.0\n"
    )
    files["backend/app/__init__.py"] = ""
    files["backend/app/core/__init__.py"] = ""
    files["backend/app/api/__init__.py"] = ""
    files["backend/app/api/routes/__init__.py"] = ""

    files["backend/app/core/config.py"] = f'''from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    app_name: str = "{project_name}"
    port: int = 8010
    host: str = "0.0.0.0"
    secret_key: str = "ecom-secret-key-32chars-min-change"
    access_token_expire_minutes: int = 60 * 24
    allow_origins: str = "http://localhost:5180,http://localhost:5173,http://127.0.0.1:5180,http://127.0.0.1:5173"
    allowed_origins: Optional[str] = None

    @property
    def cors_origins(self) -> list[str]:
        raw = self.allowed_origins if self.allowed_origins is not None else self.allow_origins
        return [o.strip() for o in raw.split(",") if o.strip()]

settings = Settings()
'''

    files["backend/app/core/database.py"] = '''import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"
DATA_FILE = DATA_DIR / "ecommerce_data.json"

class DocumentStore:
    def __init__(self):
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.file_path = DATA_FILE
        self._load()

    def _load(self):
        if self.file_path.exists():
            try:
                with open(self.file_path, "r", encoding="utf-8") as f:
                    self.data = json.load(f)
            except Exception:
                self._seed_default()
        else:
            self._seed_default()

    def _seed_default(self):
        self.data = {
            "products": [
                {
                    "id": "p-1",
                    "name": "Wireless Noise-Canceling Headphones",
                    "category": "Electronics",
                    "price": 129.99,
                    "rating": 4.8,
                    "stock": 25,
                    "description": "Premium over-ear headphones with 30-hour battery life and deep bass.",
                },
                {
                    "id": "p-2",
                    "name": "Minimalist Ceramic Coffee Mug",
                    "category": "Home & Living",
                    "price": 24.50,
                    "rating": 4.6,
                    "stock": 40,
                    "description": "Artisan handmade matte ceramic mug, microwave and dishwasher safe.",
                },
                {
                    "id": "p-3",
                    "name": "Mechanical Gaming Keyboard",
                    "category": "Electronics",
                    "price": 89.00,
                    "rating": 4.9,
                    "stock": 18,
                    "description": "RGB backlit mechanical keyboard with tactile blue switches and aluminum frame.",
                },
                {
                    "id": "p-4",
                    "name": "Organic Cotton Crewneck Sweater",
                    "category": "Apparel",
                    "price": 54.00,
                    "rating": 4.7,
                    "stock": 30,
                    "description": "100% sustainably sourced organic cotton with ribbed cuffs and relaxed fit.",
                },
                {
                    "id": "p-5",
                    "name": "Stainless Steel Thermal Water Bottle",
                    "category": "Home & Living",
                    "price": 32.00,
                    "rating": 4.8,
                    "stock": 50,
                    "description": "Double-wall vacuum insulation keeps liquids cold for 24 hours or hot for 12.",
                },
                {
                    "id": "p-6",
                    "name": "Leather Cardholder Wallet",
                    "category": "Apparel",
                    "price": 38.00,
                    "rating": 4.5,
                    "stock": 15,
                    "description": "Full-grain genuine leather slim wallet with RFID blocking technology.",
                }
            ],
            "orders": [
                {
                    "id": "ord-101",
                    "customer_name": "Emma Watson",
                    "customer_email": "emma@example.com",
                    "address": "742 Evergreen Terrace, Springfield",
                    "total": 154.49,
                    "status": "Delivered",
                    "items": [
                        {"product_id": "p-1", "name": "Wireless Noise-Canceling Headphones", "quantity": 1, "price": 129.99},
                        {"product_id": "p-2", "name": "Minimalist Ceramic Coffee Mug", "quantity": 1, "price": 24.50}
                    ],
                    "created_at": datetime.now(timezone.utc).isoformat(),
                }
            ]
        }
        self._save()

    def _save(self):
        with open(self.file_path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2)

    def find_all(self, collection: str, query: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        items = self.data.get(collection, [])
        if not query:
            return items
        res = []
        for item in items:
            match = True
            for k, v in query.items():
                if item.get(k) != v:
                    match = False
                    break
            if match:
                res.append(item)
        return res

    def find_one(self, collection: str, query: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        results = self.find_all(collection, query)
        return results[0] if results else None

    def insert(self, collection: str, doc: Dict[str, Any]) -> Dict[str, Any]:
        if "id" not in doc:
            prefix = "ord-" if collection == "orders" else "p-"
            doc["id"] = prefix + str(uuid.uuid4())[:8]
        if "created_at" not in doc:
            doc["created_at"] = datetime.now(timezone.utc).isoformat()
        if collection not in self.data:
            self.data[collection] = []
        self.data[collection].append(doc)
        self._save()
        return doc

db = DocumentStore()
'''

    files["backend/app/api/routes/products.py"] = '''from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.core.database import db

router = APIRouter()

class ProductCreate(BaseModel):
    name: str
    category: str
    price: float
    description: Optional[str] = ""
    stock: Optional[int] = 20

@router.get("")
def list_products(category: Optional[str] = None, search: Optional[str] = None):
    query = {"category": category} if category and category != "All" else None
    items = db.find_all("products", query)
    if search:
        s = search.lower()
        items = [p for p in items if s in p.get("name", "").lower() or s in p.get("description", "").lower()]
    return items

@router.get("/{product_id}")
def get_product(product_id: str):
    product = db.find_one("products", {"id": product_id})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product

@router.post("")
def create_product(product: ProductCreate):
    created = db.insert("products", product.model_dump())
    return created
'''

    files["backend/app/api/routes/orders.py"] = '''from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any
from app.core.database import db

router = APIRouter()

class OrderItem(BaseModel):
    product_id: str
    name: str
    quantity: int
    price: float

class OrderCreate(BaseModel):
    customer_name: str
    customer_email: str
    address: str
    items: List[OrderItem]

@router.get("")
def list_orders():
    return db.find_all("orders")

@router.post("")
def place_order(order_data: OrderCreate):
    if not order_data.items:
        raise HTTPException(status_code=400, detail="Cannot place an empty order.")
    
    total = sum(i.quantity * i.price for i in order_data.items)
    doc = {
        "customer_name": order_data.customer_name,
        "customer_email": order_data.customer_email,
        "address": order_data.address,
        "total": round(total, 2),
        "status": "Confirmed",
        "items": [i.model_dump() for i in order_data.items],
    }
    created = db.insert("orders", doc)
    return created
'''

    files["backend/app/api/routes/dashboard.py"] = '''from fastapi import APIRouter
from app.core.database import db

router = APIRouter()

@router.get("/stats")
def get_stats():
    products = db.find_all("products")
    orders = db.find_all("orders")
    total_sales = sum(o.get("total", 0.0) for o in orders)
    
    return {
        "total_products": len(products),
        "total_orders": len(orders),
        "total_revenue": round(total_sales, 2),
    }
'''

    files["backend/app/main.py"] = '''from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.core.config import settings
from app.api.routes import products, orders, dashboard

app = FastAPI(title=settings.app_name, version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:[0-9]+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(products.router, prefix="/api/products", tags=["Products"])
app.include_router(orders.router, prefix="/api/orders", tags=["Orders"])
app.include_router(dashboard.router, prefix="/api/dashboard", tags=["Dashboard"])

@app.get("/api/health")
def health():
    return {"status": "success", "message": f"{settings.app_name} backend is running"}

_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if _DIST.exists():
    app.mount("/assets", StaticFiles(directory=str(_DIST / "assets")), name="assets")
    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        return FileResponse(str(_DIST / "index.html"))
'''

    files["backend/tests/__init__.py"] = ""
    files["backend/tests/test_api.py"] = '''import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app

@pytest.mark.asyncio
async def test_health():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.get("/api/health")
        assert res.status_code == 200

@pytest.mark.asyncio
async def test_products_and_order():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        p_res = await client.get("/api/products")
        assert p_res.status_code == 200
        assert len(p_res.json()) >= 1

        ord_res = await client.post("/api/orders", json={
            "customer_name": "Test Shopper",
            "customer_email": "test@shop.com",
            "address": "123 Main St",
            "items": [{"product_id": "p-1", "name": "Headphones", "quantity": 1, "price": 99.99}]
        })
        assert ord_res.status_code == 200
        assert ord_res.json()["status"] == "Confirmed"
'''

    # --- FRONTEND ---
    files["frontend/package.json"] = '''{
  "name": "ecom-frontend",
  "private": true,
  "version": "1.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite --port 5180",
    "build": "vite build",
    "preview": "vite preview --port 5180"
  },
  "dependencies": {
    "react": "^19.0.0",
    "react-dom": "^19.0.0"
  },
  "devDependencies": {
    "@tailwindcss/vite": "^4.0.0",
    "@vitejs/plugin-react": "^4.3.0",
    "tailwindcss": "^4.0.0",
    "vite": "^6.0.0"
  }
}'''

    files["frontend/vite.config.js"] = '''import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5180,
  },
});'''

    files["frontend/index.html"] = f'''<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>{project_name}</title>
  </head>
  <body class="bg-slate-50 text-slate-900 antialiased font-sans">
    <div id="root"></div>
    <script type="module" src="/src/main.jsx"></script>
  </body>
</html>'''

    files["frontend/src/index.css"] = '''@import "tailwindcss";
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
}
'''

    files["frontend/src/main.jsx"] = '''import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import './index.css';

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);'''

    files["frontend/src/services/api.js"] = '''const BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8010/api';

async function apiCall(endpoint, options = {}) {
  const headers = { 'Content-Type': 'application/json', ...options.headers };
  try {
    const res = await fetch(`${BASE_URL}${endpoint}`, { ...options, headers });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || `Request failed (${res.status})`);
    return { data, error: null };
  } catch (err) {
    return { data: null, error: err.message };
  }
}

export const api = {
  getProducts: (params = {}) => {
    const query = new URLSearchParams(params).toString();
    return apiCall(`/products${query ? `?${query}` : ''}`);
  },
  placeOrder: (data) => apiCall('/orders', { method: 'POST', body: JSON.stringify(data) }),
  getOrders: () => apiCall('/orders'),
  getStats: () => apiCall('/dashboard/stats'),
};'''

    files["frontend/src/App.jsx"] = '''import { useState, useEffect } from 'react';
import { api } from './services/api';

const CATEGORIES = ['All', 'Electronics', 'Home & Living', 'Apparel'];

export default function App() {
  const [products, setProducts] = useState([]);
  const [orders, setOrders] = useState([]);
  const [activeCategory, setActiveCategory] = useState('All');
  const [search, setSearch] = useState('');
  const [cart, setCart] = useState([]);
  const [showCart, setShowCart] = useState(false);
  const [showCheckout, setShowCheckout] = useState(false);
  const [viewOrders, setViewOrders] = useState(false);
  const [orderNotice, setOrderNotice] = useState(null);

  const [checkoutForm, setCheckoutForm] = useState({
    customer_name: '',
    customer_email: '',
    address: '',
  });

  const loadProducts = async () => {
    const res = await api.getProducts({
      category: activeCategory,
      ...(search ? { search } : {}),
    });
    if (res.data) setProducts(res.data);
  };

  useEffect(() => {
    loadProducts();
  }, [activeCategory, search]);

  const loadOrders = async () => {
    const res = await api.getOrders();
    if (res.data) setOrders(res.data);
  };

  const addToCart = (product) => {
    setCart((prev) => {
      const existing = prev.find((item) => item.product_id === product.id);
      if (existing) {
        return prev.map((item) =>
          item.product_id === product.id ? { ...item, quantity: item.quantity + 1 } : item
        );
      }
      return [...prev, { product_id: product.id, name: product.name, price: product.price, quantity: 1 }];
    });
  };

  const updateQuantity = (productId, delta) => {
    setCart((prev) =>
      prev
        .map((item) => {
          if (item.product_id === productId) {
            const newQty = item.quantity + delta;
            return newQty > 0 ? { ...item, quantity: newQty } : null;
          }
          return item;
        })
        .filter(Boolean)
    );
  };

  const totalItems = cart.reduce((sum, item) => sum + item.quantity, 0);
  const cartSubtotal = cart.reduce((sum, item) => sum + item.quantity * item.price, 0);

  const handleCheckoutSubmit = async (e) => {
    e.preventDefault();
    if (cart.length === 0) return;
    const res = await api.placeOrder({
      ...checkoutForm,
      items: cart,
    });
    if (res.data) {
      setOrderNotice(`Order placed successfully! Order ID: ${res.data.id} - Total: $${res.data.total}`);
      setCart([]);
      setShowCheckout(false);
      setShowCart(false);
      setCheckoutForm({ customer_name: '', customer_email: '', address: '' });
      setTimeout(() => setOrderNotice(null), 6000);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col font-sans">
      {/* Navbar */}
      <header className="sticky top-0 z-40 bg-white border-b border-slate-200 shadow-2xs">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="w-9 h-9 rounded-xl bg-emerald-600 text-white font-extrabold flex items-center justify-center text-sm shadow-xs">
              NM
            </span>
            <div>
              <h1 className="text-base font-bold text-slate-900 leading-tight">__PROJECT_NAME__</h1>
              <p className="text-[11px] text-slate-500">Premium Curated Marketplace</p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <input
              type="text"
              placeholder="Search store..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="px-3 py-1.5 text-xs bg-slate-100 border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-emerald-600 w-36 sm:w-56"
            />
            <button
              onClick={() => {
                setViewOrders(!viewOrders);
                if (!viewOrders) loadOrders();
              }}
              className="px-3 py-1.5 border border-slate-200 text-slate-700 hover:bg-slate-50 rounded-lg text-xs font-semibold"
            >
              {viewOrders ? 'Back to Store' : 'Orders'}
            </button>
            <button
              onClick={() => setShowCart(true)}
              className="px-3.5 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white font-semibold rounded-lg text-xs flex items-center gap-1.5 shadow-xs"
            >
              <span>🛒 Cart</span>
              <span className="px-1.5 py-0.2 bg-white text-emerald-800 rounded-full font-bold text-[10px]">
                {totalItems}
              </span>
            </button>
          </div>
        </div>
      </header>

      {/* Main */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-6 space-y-6">
        {orderNotice && (
          <div className="p-4 bg-emerald-50 border border-emerald-200 text-emerald-900 text-xs rounded-xl font-bold flex items-center justify-between">
            <span>✓ {orderNotice}</span>
            <button onClick={() => setOrderNotice(null)} className="text-emerald-700 hover:text-emerald-900">✕</button>
          </div>
        )}

        {viewOrders ? (
          <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-2xs space-y-4">
            <h2 className="text-base font-bold text-slate-900">Customer Order History ({orders.length})</h2>
            {orders.length === 0 ? (
              <p className="text-xs text-slate-400 italic">No orders recorded yet.</p>
            ) : (
              <div className="divide-y divide-slate-100">
                {orders.map((o) => (
                  <div key={o.id} className="py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-bold text-slate-900">{o.id}</span>
                        <span className="text-slate-400">· {o.customer_name} ({o.customer_email})</span>
                        <span className="px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 font-bold uppercase text-[10px]">{o.status}</span>
                      </div>
                      <p className="text-[11px] text-slate-500 mt-1">Delivery: {o.address}</p>
                      <div className="flex gap-2 text-[11px] text-slate-600 mt-1">
                        {o.items?.map((it, idx) => (
                          <span key={idx} className="bg-slate-50 border px-1.5 py-0.5 rounded">{it.quantity}x {it.name}</span>
                        ))}
                      </div>
                    </div>
                    <span className="font-bold text-emerald-700 text-sm whitespace-nowrap">${Number(o.total).toFixed(2)}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        ) : (
          <>
            {/* Hero Banner */}
            <div className="bg-gradient-to-r from-emerald-600 to-teal-700 rounded-2xl p-6 sm:p-8 text-white shadow-sm flex flex-col sm:flex-row items-center justify-between gap-6">
              <div className="space-y-2 text-center sm:text-left">
                <span className="px-2.5 py-0.5 rounded-full bg-white/20 text-white text-[11px] font-bold uppercase tracking-wider">Curated Store</span>
                <h2 className="text-2xl sm:text-3xl font-extrabold tracking-tight">Exceptional Quality Essentials</h2>
                <p className="text-emerald-100 text-xs sm:text-sm max-w-md">Discover artisan craft goods, modern tech accessories, and sustainable apparel delivered to your door.</p>
              </div>
            </div>

            {/* Category Filter Chips */}
            <div className="flex items-center gap-2 overflow-x-auto pb-1 text-xs">
              {CATEGORIES.map((cat) => (
                <button
                  key={cat}
                  onClick={() => setActiveCategory(cat)}
                  className={`px-4 py-1.5 rounded-full font-semibold transition-colors ${
                    activeCategory === cat
                      ? 'bg-emerald-600 text-white shadow-2xs'
                      : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-100'
                  }`}
                >
                  {cat}
                </button>
              ))}
            </div>

            {/* Products Grid */}
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-5">
              {products.map((p) => (
                <div key={p.id} className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs flex flex-col justify-between hover:border-emerald-300 transition-all">
                  <div>
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-[10px] px-2 py-0.5 rounded bg-slate-100 text-slate-600 font-semibold">{p.category}</span>
                      <span className="text-xs font-bold text-amber-500">★ {p.rating || '4.8'}</span>
                    </div>
                    <h3 className="font-bold text-slate-900 text-sm">{p.name}</h3>
                    <p className="text-xs text-slate-500 mt-1 line-clamp-2 leading-relaxed">{p.description}</p>
                  </div>

                  <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between">
                    <div>
                      <span className="text-xs text-slate-400">Price</span>
                      <p className="text-base font-extrabold text-slate-900">${Number(p.price).toFixed(2)}</p>
                    </div>
                    <button
                      onClick={() => addToCart(p)}
                      className="px-3.5 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white font-semibold rounded-lg text-xs shadow-xs"
                    >
                      + Add to Cart
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </>
        )}
      </main>

      {/* Slide-over Shopping Cart */}
      {showCart && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-xs flex justify-end">
          <div className="bg-white w-full max-w-md h-full shadow-2xl flex flex-col p-6 space-y-4">
            <div className="flex items-center justify-between border-b pb-3">
              <h3 className="font-bold text-slate-900 text-sm">Your Shopping Cart ({totalItems})</h3>
              <button onClick={() => setShowCart(false)} className="text-slate-400 hover:text-slate-600 font-bold text-sm">✕</button>
            </div>

            <div className="flex-1 overflow-y-auto divide-y divide-slate-100 space-y-2">
              {cart.map((item) => (
                <div key={item.product_id} className="py-2.5 flex items-center justify-between gap-3 text-xs">
                  <div>
                    <p className="font-bold text-slate-900">{item.name}</p>
                    <p className="text-slate-500">${Number(item.price).toFixed(2)} each</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <button onClick={() => updateQuantity(item.product_id, -1)} className="w-6 h-6 rounded bg-slate-100 font-bold text-slate-600 hover:bg-slate-200">-</button>
                    <span className="font-bold text-slate-800">{item.quantity}</span>
                    <button onClick={() => updateQuantity(item.product_id, 1)} className="w-6 h-6 rounded bg-slate-100 font-bold text-slate-600 hover:bg-slate-200">+</button>
                    <span className="font-bold text-slate-900 ml-2">${(item.price * item.quantity).toFixed(2)}</span>
                  </div>
                </div>
              ))}
              {cart.length === 0 && (
                <div className="text-center py-12 text-slate-400 italic text-xs">Your cart is empty.</div>
              )}
            </div>

            <div className="border-t pt-4 space-y-3">
              <div className="flex items-center justify-between text-sm font-bold text-slate-900">
                <span>Subtotal:</span>
                <span>${cartSubtotal.toFixed(2)}</span>
              </div>
              <button
                disabled={cart.length === 0}
                onClick={() => {
                  setShowCart(false);
                  setShowCheckout(true);
                }}
                className="w-full py-2.5 bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white rounded-lg text-xs font-bold shadow-xs transition-colors"
              >
                Proceed to Checkout →
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Checkout Modal */}
      {showCheckout && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl border border-slate-200 p-6 max-w-md w-full shadow-lg space-y-4">
            <div className="flex items-center justify-between pb-2 border-b border-slate-100">
              <h3 className="font-bold text-slate-900 text-sm">Order Checkout</h3>
              <button onClick={() => setShowCheckout(false)} className="text-slate-400 hover:text-slate-600 font-bold text-sm">✕</button>
            </div>

            <form onSubmit={handleCheckoutSubmit} className="space-y-3 text-xs">
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Full Name *</label>
                <input
                  required
                  value={checkoutForm.customer_name}
                  onChange={(e) => setCheckoutForm({ ...checkoutForm, customer_name: e.target.value })}
                  className="w-full px-3 py-2 border rounded-lg border-slate-300"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Email Address *</label>
                <input
                  required
                  type="email"
                  value={checkoutForm.customer_email}
                  onChange={(e) => setCheckoutForm({ ...checkoutForm, customer_email: e.target.value })}
                  className="w-full px-3 py-2 border rounded-lg border-slate-300"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Shipping Address *</label>
                <textarea
                  required
                  rows={2}
                  value={checkoutForm.address}
                  onChange={(e) => setCheckoutForm({ ...checkoutForm, address: e.target.value })}
                  className="w-full px-3 py-2 border rounded-lg border-slate-300"
                />
              </div>

              <div className="pt-2 border-t flex items-center justify-between text-xs font-bold text-slate-900">
                <span>Total Due:</span>
                <span className="text-sm text-emerald-700">${cartSubtotal.toFixed(2)}</span>
              </div>

              <button
                type="submit"
                className="w-full py-2.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-bold shadow-xs mt-2"
              >
                Confirm & Place Order
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}'''.replace('__PROJECT_NAME__', project_name)

    return files
