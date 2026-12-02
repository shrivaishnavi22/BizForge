"""
Automated Test Runner for Generated Backend Projects.
Runs sanity integration tests against generated FastAPI applications
to verify working authentication, database operations, and stock logic.
"""
from __future__ import annotations

import importlib.util
import os
import sys
import threading
from pathlib import Path
from typing import Any, Dict, List

_RUNNER_LOCK = threading.Lock()


class TestRunner:
    """Executes automated tests on generated software projects."""

    @staticmethod
    def run_backend_tests(project_dir: Path) -> Dict[str, Any]:
        """
        Dynamically imports the generated FastAPI app and runs tests using httpx.
        Isolates `app.*` entries in sys.modules so the generated project's `app`
        package never collides with BizForge's own `app` package.
        Returns a dict with test results.
        """
        backend_dir = project_dir / "backend"
        app_file = backend_dir / "app" / "main.py"

        if not app_file.exists():
            return {
                "success": False,
                "message": f"Backend entrypoint '{app_file}' not found.",
                "passed_tests": 0,
                "total_tests": 0,
                "failures": ["Backend main.py missing"],
            }

        backend_str = str(backend_dir.resolve())
        passed = 0
        total = 0
        failures: List[str] = []

        with _RUNNER_LOCK:
            orig_sys_path = list(sys.path)
            saved_app_modules = {
                name: mod
                for name, mod in list(sys.modules.items())
                if name == "app" or name.startswith("app.")
            }
            for name in saved_app_modules:
                del sys.modules[name]

            if backend_str in sys.path:
                sys.path.remove(backend_str)
            sys.path.insert(0, backend_str)

            try:
                return TestRunner._run_isolated(app_file)
            finally:
                for name in [
                    n for n in list(sys.modules.keys())
                    if n == "app" or n.startswith("app.")
                ]:
                    del sys.modules[name]
                sys.modules.update(saved_app_modules)
                sys.path[:] = orig_sys_path

    @staticmethod
    def _run_isolated(app_file: Path) -> Dict[str, Any]:
        passed = 0
        total = 0
        failures: List[str] = []

        try:
            # Import generated app
            spec = importlib.util.spec_from_file_location("generated_app", str(app_file))
            if not spec or not spec.loader:
                return {
                    "success": False,
                    "message": "Failed to create module spec for generated app.",
                    "passed_tests": 0,
                    "total_tests": 0,
                    "failures": ["Spec loader failure"],
                }

            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            gen_app = getattr(module, "app", None)

            if not gen_app:
                return {
                    "success": False,
                    "message": "FastAPI 'app' instance not found in generated main.py.",
                    "passed_tests": 0,
                    "total_tests": 0,
                    "failures": ["No app object in main.py"],
                }

            # Use starlette / fastapi TestClient
            from starlette.testclient import TestClient

            client = TestClient(gen_app)

            # Test 1: Health check
            total += 1
            try:
                res = client.get("/api/health")
                if res.status_code == 200 and res.json().get("status") == "success":
                    passed += 1
                else:
                    failures.append(f"Health check failed (status: {res.status_code})")
            except Exception as e:
                failures.append(f"Health check exception: {str(e)}")

            # Test 2: Auth Login (Admin seed)
            total += 1
            token = None
            try:
                res = client.post(
                    "/api/auth/login",
                    json={"email": "admin@example.com", "password": "admin123"},
                )
                if res.status_code == 200 and "access_token" in res.json():
                    passed += 1
                    token = res.json()["access_token"]
                else:
                    failures.append(f"Auth login failed (status: {res.status_code}): {res.text}")
            except Exception as e:
                failures.append(f"Auth login exception: {str(e)}")

            routes = [getattr(r, "path", "") for r in getattr(gen_app, "routes", [])]
            auth_headers = {"Authorization": f"Bearer {token}"} if token else {}

            # 3. Domain-Specific Verification based on app endpoints
            if "/api/suppliers" in routes and "/api/products" in routes:
                # 3a. Create Supplier
                total += 1
                sup_id = None
                try:
                    s_res = client.post(
                        "/api/suppliers",
                        json={
                            "name": "Acme Test Logistics",
                            "contact_name": "Test Rep",
                            "phone": "555-0100",
                            "email": "test@acme.com",
                            "address": "100 Warehouse Way",
                        },
                        headers=auth_headers,
                    )
                    if s_res.status_code == 200 and "id" in s_res.json():
                        passed += 1
                        sup_id = s_res.json()["id"]
                    else:
                        failures.append(f"Supplier creation failed: {s_res.text}")
                except Exception as e:
                    failures.append(f"Supplier creation exception: {str(e)}")

                # 3b. Create Product
                total += 1
                prod_id = None
                try:
                    p_res = client.post(
                        "/api/products",
                        json={
                            "sku": "VAL-SKU-001",
                            "name": "High Precision Mouse",
                            "category": "Electronics",
                            "unit_cost": 25.0,
                            "unit_price": 59.99,
                            "stock_quantity": 10,
                            "low_stock_threshold": 12,
                        },
                        headers=auth_headers,
                    )
                    if p_res.status_code == 200 and "id" in p_res.json():
                        passed += 1
                        prod_id = p_res.json()["id"]
                    else:
                        failures.append(f"Product creation failed: {p_res.text}")
                except Exception as e:
                    failures.append(f"Product creation exception: {str(e)}")

                # 3c. Record Purchase (Restock +15 -> 25)
                if prod_id and sup_id:
                    total += 1
                    try:
                        po_res = client.post(
                            "/api/purchases",
                            json={
                                "product_id": prod_id,
                                "supplier_id": sup_id,
                                "quantity": 15,
                                "unit_cost": 25.0,
                            },
                            headers=auth_headers,
                        )
                        if po_res.status_code == 200:
                            passed += 1
                        else:
                            failures.append(f"Purchase order failed: {po_res.text}")
                    except Exception as e:
                        failures.append(f"Purchase order exception: {str(e)}")

                    # 3d. Record Sale (Order -5 -> 20)
                    total += 1
                    try:
                        sale_res = client.post(
                            "/api/sales",
                            json={
                                "product_id": prod_id,
                                "customer_name": "Test Client",
                                "quantity": 5,
                                "unit_price": 59.99,
                            },
                            headers=auth_headers,
                        )
                        if sale_res.status_code == 200:
                            passed += 1
                        else:
                            failures.append(f"Sale order failed: {sale_res.text}")
                    except Exception as e:
                        failures.append(f"Sale order exception: {str(e)}")

            elif "/api/leads" in routes and "/api/customers" in routes:
                # CRM Domain Tests
                total += 1
                try:
                    c_res = client.get("/api/customers", headers=auth_headers)
                    if c_res.status_code == 200:
                        passed += 1
                    else:
                        failures.append(f"CRM customer list failed: {c_res.status_code}")
                except Exception as e:
                    failures.append(f"CRM test error: {e}")

                total += 1
                try:
                    l_res = client.get("/api/leads", headers=auth_headers)
                    if l_res.status_code == 200:
                        passed += 1
                    else:
                        failures.append(f"CRM leads list failed: {l_res.status_code}")
                except Exception as e:
                    failures.append(f"CRM test error: {e}")

            elif "/api/projects" in routes and "/api/messages" in routes:
                # Portfolio Domain Tests
                total += 1
                try:
                    p_res = client.get("/api/projects")
                    if p_res.status_code == 200:
                        passed += 1
                    else:
                        failures.append(f"Portfolio projects failed: {p_res.status_code}")
                except Exception as e:
                    failures.append(f"Portfolio test error: {e}")

                total += 1
                try:
                    m_res = client.post("/api/messages", json={
                        "name": "Test Visitor",
                        "email": "visitor@example.com",
                        "subject": "Inquiry",
                        "content": "Automated verification message"
                    })
                    if m_res.status_code == 200:
                        passed += 1
                    else:
                        failures.append(f"Portfolio message post failed: {m_res.status_code}")
                except Exception as e:
                    failures.append(f"Portfolio test error: {e}")

            elif "/api/tasks" in routes:
                # Task Management Tests
                total += 1
                try:
                    t_res = client.get("/api/tasks")
                    if t_res.status_code == 200:
                        passed += 1
                    else:
                        failures.append(f"Tasks list failed: {t_res.status_code}")
                except Exception as e:
                    failures.append(f"Tasks test error: {e}")

            elif "/api/blueprint" in routes:
                # Dynamic / Universal Generator Tests
                total += 1
                try:
                    bp_res = client.get("/api/blueprint")
                    if bp_res.status_code == 200 and "business_name" in bp_res.json():
                        passed += 1
                    else:
                        failures.append(f"Blueprint failed: {bp_res.status_code}")
                except Exception as e:
                    failures.append(f"Blueprint exception: {e}")

                # Test inquiry submission (no auth required)
                total += 1
                try:
                    inq_res = client.post("/api/inquiries", json={
                        "name": "Test User",
                        "email": "test@example.com",
                        "topic": "Test Booking",
                        "details": "Automated test inquiry",
                    })
                    if inq_res.status_code == 200 and "id" in inq_res.json():
                        passed += 1
                    else:
                        failures.append(f"Inquiry submission failed: {inq_res.status_code}: {inq_res.text}")
                except Exception as e:
                    failures.append(f"Inquiry submission exception: {e}")

                # Test authenticated inquiries list
                total += 1
                try:
                    inq_list = client.get("/api/inquiries", headers=auth_headers)
                    if inq_list.status_code == 200:
                        passed += 1
                    else:
                        failures.append(f"Inquiries list failed: {inq_list.status_code}")
                except Exception as e:
                    failures.append(f"Inquiries list exception: {e}")

            elif "/api/inquiries" in routes:
                # Landing Page Tests (no auth required on this template)
                total += 1
                try:
                    i_res = client.get("/api/inquiries")
                    if i_res.status_code == 200:
                        passed += 1
                    else:
                        failures.append(f"Inquiries list failed: {i_res.status_code}")
                except Exception as e:
                    failures.append(f"Inquiries test error: {e}")

            elif "/api/orders" in routes and "/api/products" in routes:
                # E-commerce Tests
                total += 1
                try:
                    p_res = client.get("/api/products")
                    if p_res.status_code == 200:
                        passed += 1
                    else:
                        failures.append(f"Ecom products failed: {p_res.status_code}")
                except Exception as e:
                    failures.append(f"Ecom test error: {e}")

            if "/api/dashboard/stats" in routes:
                total += 1
                try:
                    dash_res = client.get("/api/dashboard/stats", headers=auth_headers)
                    if dash_res.status_code == 200:
                        passed += 1
                    else:
                        failures.append(f"Dashboard stats failed: {dash_res.text}")
                except Exception as e:
                    failures.append(f"Dashboard stats exception: {str(e)}")

            success = (passed == total and total > 0)
            return {
                "success": success,
                "passed_tests": passed,
                "total_tests": total,
                "failures": failures,
                "message": f"{passed}/{total} backend tests passed successfully.",
            }

        except Exception as e:
            return {
                "success": False,
                "passed_tests": passed,
                "total_tests": total,
                "failures": [f"Runner error: {str(e)}"],
                "message": f"Test runner execution failed: {str(e)}",
            }


test_runner = TestRunner()

