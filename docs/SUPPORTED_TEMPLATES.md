# BizForge AI — Supported Application Templates

BizForge AI provides six battle-tested, production-grade application templates designed to turn natural-language business specifications into fully functional, runnable software.

Each template includes a dedicated FastAPI backend, database schema, and React frontend with real interactive state and data persistence.

---

## 1. Developer / Professional Portfolio

- **Domain Category:** `portfolio`, `developer_portfolio`, `resume`
- **Target Users:** Software developers, designers, freelancers, technical consultants.
- **Frontend Architecture:**
  - *Hero Section:* Dynamic greeting, developer headline, social links.
  - *Projects Showcase:* Filterable grid of past work with repository links and demo URLs.
  - *Skills Matrix:* Categorized technical skills with proficiency tags.
  - *Interactive Contact Form:* Message submission with client-side validation.
- **Backend Architecture:**
  - `GET /api/portfolio`: Returns complete profile metadata.
  - `GET /api/projects`: Lists portfolio projects.
  - `POST /api/contact`: Persists inbound contact messages to SQLite/JSON.

---

## 2. Customer Relationship Management (CRM)

- **Domain Category:** `crm`, `business_crm`, `sales_pipeline`
- **Target Users:** Small business owners, sales representatives, agencies.
- **Frontend Architecture:**
  - *Metrics Overview:* Total leads, conversion rate, pipeline value, active accounts.
  - *Lead Pipeline:* Stage tracking (New, Contacted, Qualified, Proposal, Won, Lost).
  - *Customer Directory:* Searchable table with contact details, company, and deal size.
  - *New Lead / Deal Modal:* Form with validation and real-time list update.
- **Backend Architecture:**
  - `GET /api/customers`, `POST /api/customers`: Customer CRUD.
  - `GET /api/leads`, `POST /api/leads`, `PUT /api/leads/{id}/stage`: Pipeline stage progression.
  - `GET /api/dashboard/stats`: Aggregated deal statistics and revenue projections.

---

## 3. Smart Inventory Manager

- **Domain Category:** `inventory`, `inventory_management`, `warehouse`
- **Target Users:** Retailers, wholesale suppliers, manufacturers, e-commerce warehouses.
- **Frontend Architecture:**
  - *Live Inventory Table:* Real-time stock levels, SKU, reorder points, category filters.
  - *Suppliers Management:* Vendor profiles, contact details, supplied product catalogs.
  - *Purchase Orders:* Stock increment transactions with supplier linking.
  - *Sales Register:* Stock decrement transactions with customer receipt generation.
  - *Low-Stock Warnings:* Automated alerts when items drop below threshold.
- **Backend Architecture:**
  - `GET /api/products`, `POST /api/products`, `PUT /api/products/{id}`: Product catalog.
  - `POST /api/purchases`: Automatically increments product quantity.
  - `POST /api/sales`: Validates available quantity, prevents negative inventory, decrements stock atomically.
  - `GET /api/reports/stock`: Real-time stock valuations and turnover metrics.

---

## 4. Task & Kanban Management

- **Domain Category:** `tasks`, `task_management`, `kanban`, `project_tracking`
- **Target Users:** Product managers, agile development teams, operational staff.
- **Frontend Architecture:**
  - *Kanban Board:* Multi-column workflow (`Backlog` → `To Do` → `In Progress` → `Review` → `Done`).
  - *Task Cards:* Priority indicators (Low, Medium, High, Urgent), assignee badges, due dates.
  - *Task Drawer:* Edit task descriptions, change stages, or remove completed items.
- **Backend Architecture:**
  - `GET /api/tasks`, `POST /api/tasks`: Task creation and querying.
  - `PUT /api/tasks/{id}/move`: Stage transitions with updated timestamps.
  - `DELETE /api/tasks/{id}`: Soft/hard task removal.

---

## 5. E-Commerce Store

- **Domain Category:** `ecommerce`, `store`, `shop`, `online_retail`
- **Target Users:** Online merchants, boutique stores, digital merchandise sellers.
- **Frontend Architecture:**
  - *Product Grid:* Categorized merchandise with price, badges, and stock indicators.
  - *Product Detail Modal:* Descriptions, specifications, and quantity selectors.
  - *Slide-Out Shopping Cart:* Real-time line-item subtotal calculations and item removal.
  - *Checkout Workflow:* Shipping details, order placement, and confirmation screen.
- **Backend Architecture:**
  - `GET /api/products`: Public store catalog.
  - `POST /api/orders`: Validates stock, creates order record, and adjusts inventory levels.
  - `GET /api/orders`: Order history and fulfillment tracking.

---

## 6. Business Landing Page

- **Domain Category:** `landing`, `landing_page`, `business_website`, `saas`
- **Target Users:** Startups, service firms, SaaS launches, local businesses.
- **Frontend Architecture:**
  - *Hero Section:* Compelling headline, call-to-action button, responsive product graphic.
  - *Feature Grid:* Interactive cards detailing value propositions.
  - *Social Proof & Testimonials:* Customer reviews and partner badges.
  - *Inquiry Form:* Lead capture with immediate feedback notifications.
- **Backend Architecture:**
  - `POST /api/inquiries`: Lead and prospect capture.
  - `POST /api/subscribers`: Newsletter and early-access email collection.

---

## 7. Custom Business Requirements & Domain Extensibility

When a user provides requirements outside the 6 core templates (such as Clinic Management, School Portal, Restaurant Reservation, or Expense Tracking):
1. **AI Domain Analysis:** Ollama analyzes the domain, extracts custom entities, and determines the closest architectural archetype.
2. **Deterministic Scaffolding:** `TemplateEngine.get_project_files()` maps the custom schema into a functional modular skeleton.
3. **Extensibility:** New templates can be added by creating a template module in `backend/app/generation/templates/` and registering its route in `TemplateEngine.get_project_files()`.
