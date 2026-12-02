"""
Dynamic Universal Website Generation Engine for BizForge AI.

Transforms any analyzed business prompt (or raw prompt + project plan) into a
domain-specific WebsiteBlueprint and generates a complete, runnable FastAPI +
React 19 + Vite + Tailwind CSS full-stack web application with real JSON/Mongo
persistence, CRUD APIs, search/filtering, booking/order/contact workflows,
and admin portal.
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Universal Blueprint Schemas
# ---------------------------------------------------------------------------

class BlueprintEntity(BaseModel):
    """Represents a persistent data collection/entity in the generated app."""
    key: str = Field(..., description="Snake_case collection key, e.g., menu_items, doctors, rooms")
    label: str = Field(..., description="Human plural label, e.g., Menu Items, Doctors, Rooms")
    singular: str = Field(..., description="Human singular label, e.g., Menu Item, Doctor, Room")
    description: str = ""
    primary_field: str = "title"
    secondary_field: str = "category"
    price_field: Optional[str] = None
    status_options: List[str] = Field(default_factory=lambda: ["Active", "Pending", "Archived"])
    seed_items: List[Dict[str, Any]] = Field(default_factory=list)


class BlueprintPage(BaseModel):
    """Represents a navigable frontend page/section."""
    id: str
    title: str
    entity_key: Optional[str] = None
    kind: str = "catalog"  # "home" | "catalog" | "inquiry" | "admin"


class WebsiteBlueprint(BaseModel):
    """Dynamic blueprint derived from user requirements & AI analysis."""
    business_name: str
    business_domain: str
    tagline: str
    hero_title: str
    hero_subtitle: str
    accent_color: str = "indigo"  # indigo | emerald | amber | sky | rose | teal
    has_cart: bool = False
    has_booking: bool = False
    inquiry_title: str = "Get in Touch"
    inquiry_cta: str = "Submit Request"
    entities: List[BlueprintEntity] = Field(default_factory=list)
    pages: List[BlueprintPage] = Field(default_factory=list)
    requested_features: List[str] = Field(default_factory=list)
    user_roles: List[str] = Field(default_factory=lambda: ["Visitor", "Admin"])
    workflows: List[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Domain & Blueprint Derivation (works for ANY legitimate business)
# ---------------------------------------------------------------------------

def _slug_key(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "_", (text or "").lower()).strip("_")
    return cleaned or "items"


def _singularize(word: str) -> str:
    w = (word or "Item").strip()
    if w.lower().endswith("ies") and len(w) > 4:
        return w[:-3] + "y"
    if w.lower().endswith("s") and not w.lower().endswith("ss") and len(w) > 3:
        return w[:-1]
    return w


# Lightweight domain starter kits used to enrich seed data when a domain matches,
# while any unseen domain dynamically derives entities from its AI modules/prompt.
_DOMAIN_HINTS: List[Dict[str, Any]] = [
    {
        "keywords": ["restaurant", "cafe", "bistro", "food", "dining", "bakery", "catering", "kitchen", "menu"],
        "domain": "Restaurant & Food Service",
        "accent": "amber",
        "has_cart": True,
        "has_booking": True,
        "inquiry_title": "Reserve a Table",
        "inquiry_cta": "Confirm Table Reservation",
        "entities": [
            {
                "key": "menu_items",
                "label": "Menu",
                "singular": "Dish",
                "description": "Signature dishes, beverages, and chef specials",
                "primary_field": "title",
                "secondary_field": "category",
                "price_field": "price",
                "status_options": ["Available", "Chef Special", "Sold Out"],
                "seed_items": [
                    {"id": "mi-1", "title": "Wood-Fired Margherita Pizza", "category": "Mains", "description": "San Marzano tomatoes, fresh mozzarella, basil, olive oil.", "price": 16.50, "status": "Chef Special"},
                    {"id": "mi-2", "title": "Truffle Wild Mushroom Risotto", "category": "Mains", "description": "Creamy Arborio rice, roasted porcini, aged parmesan.", "price": 21.00, "status": "Available"},
                    {"id": "mi-3", "title": "Crispy Calamari & Aioli", "category": "Starters", "description": "Lightly dusted squid with lemon-garlic herb aioli.", "price": 12.00, "status": "Available"},
                    {"id": "mi-4", "title": "Artisan Tiramisu", "category": "Desserts", "description": "Espresso-soaked savoiardi with mascarpone cream.", "price": 9.50, "status": "Available"},
                ],
            },
            {
                "key": "tables",
                "label": "Dining Tables",
                "singular": "Table",
                "description": "Indoor & patio seating capacity and availability",
                "primary_field": "title",
                "secondary_field": "category",
                "status_options": ["Available", "Reserved", "Occupied"],
                "seed_items": [
                    {"id": "tb-1", "title": "Table 1 — Window Booth (4 Guests)", "category": "Main Dining", "description": "Cozy corner booth overlooking the street.", "status": "Available"},
                    {"id": "tb-2", "title": "Table 4 — Garden Patio (6 Guests)", "category": "Outdoor Patio", "description": "Heated covered patio seating.", "status": "Available"},
                    {"id": "tb-3", "title": "Chef's Counter (2 Guests)", "category": "Bar & Kitchen", "description": "Front-row view of the open kitchen.", "status": "Reserved"},
                ],
            },
        ],
    },
    {
        "keywords": ["hospital", "clinic", "healthcare", "medical", "doctor", "patient", "pharmacy", "dental"],
        "domain": "Healthcare & Hospital Management",
        "accent": "sky",
        "has_cart": False,
        "has_booking": True,
        "inquiry_title": "Book an Appointment",
        "inquiry_cta": "Schedule Appointment",
        "entities": [
            {
                "key": "doctors",
                "label": "Doctors & Specialists",
                "singular": "Doctor",
                "description": "Medical specialists and consultation schedules",
                "primary_field": "title",
                "secondary_field": "category",
                "price_field": "price",
                "status_options": ["Available", "In Consultation", "On Leave"],
                "seed_items": [
                    {"id": "doc-1", "title": "Dr. Elena Vance, MD", "category": "Cardiology", "description": "Senior Cardiologist — Mon-Fri, 09:00-16:00.", "price": 120.0, "status": "Available"},
                    {"id": "doc-2", "title": "Dr. Marcus Chen, MD", "category": "Pediatrics", "description": "Pediatric Specialist — Mon-Sat, 10:00-17:00.", "price": 90.0, "status": "Available"},
                    {"id": "doc-3", "title": "Dr. Priya Nair, MD", "category": "Orthopedics", "description": "Sports & Joint Care — Tue-Sat, 08:30-15:30.", "price": 110.0, "status": "Available"},
                ],
            },
            {
                "key": "departments",
                "label": "Departments",
                "singular": "Department",
                "description": "Hospital clinical departments and care units",
                "primary_field": "title",
                "secondary_field": "category",
                "status_options": ["Operational", "24/7 Emergency", "Appointment Only"],
                "seed_items": [
                    {"id": "dep-1", "title": "Emergency & Trauma Care", "category": "Critical Care", "description": "24/7 acute care, ambulance triage, and rapid diagnostics.", "status": "24/7 Emergency"},
                    {"id": "dep-2", "title": "Diagnostics & Lab Services", "category": "Pathology", "description": "Blood panels, MRI, CT, and digital X-ray imaging.", "status": "Operational"},
                    {"id": "dep-3", "title": "Outpatient Clinic", "category": "General Medicine", "description": "Primary consultations, vaccinations, and follow-ups.", "status": "Operational"},
                ],
            },
        ],
    },
    {
        "keywords": ["school", "college", "university", "academy", "education", "student", "faculty", "admissions", "learning", "course", "lms"],
        "domain": "Education & Learning Platform",
        "accent": "indigo",
        "has_cart": False,
        "has_booking": True,
        "inquiry_title": "Admissions & Course Inquiry",
        "inquiry_cta": "Submit Inquiry",
        "entities": [
            {
                "key": "programs",
                "label": "Academics & Courses",
                "singular": "Program",
                "description": "Academic programs, courses, and curriculum tracks",
                "primary_field": "title",
                "secondary_field": "category",
                "price_field": "price",
                "status_options": ["Open for Enrollment", "Upcoming", "Full"],
                "seed_items": [
                    {"id": "prg-1", "title": "Computer Science & AI", "category": "STEM", "description": "Core algorithms, software engineering, and applied machine learning.", "price": 1200.0, "status": "Open for Enrollment"},
                    {"id": "prg-2", "title": "Business Administration", "category": "Management", "description": "Finance, operations, entrepreneurship, and leadership.", "price": 950.0, "status": "Open for Enrollment"},
                    {"id": "prg-3", "title": "Data Analytics Bootcamp", "category": "Certificate", "description": "Hands-on SQL, Python, and visualization projects.", "price": 450.0, "status": "Upcoming"},
                ],
            },
            {
                "key": "events",
                "label": "Campus Events & Faculty",
                "singular": "Event",
                "description": "Upcoming seminars, open houses, and faculty highlights",
                "primary_field": "title",
                "secondary_field": "category",
                "status_options": ["Upcoming", "Registration Open", "Completed"],
                "seed_items": [
                    {"id": "ev-1", "title": "Fall Admissions Open House", "category": "Admissions", "description": "Campus tour, faculty Q&A, and scholarship briefing.", "status": "Registration Open"},
                    {"id": "ev-2", "title": "Annual Science & Tech Symposium", "category": "Academic Event", "description": "Student project showcase and keynote lectures.", "status": "Upcoming"},
                ],
            },
        ],
    },
    {
        "keywords": ["hotel", "resort", "hostel", "lodging", "stay", "hospitality", "room booking", "rooms", "check-in"],
        "domain": "Hospitality & Hotel Booking",
        "accent": "teal",
        "has_cart": False,
        "has_booking": True,
        "inquiry_title": "Book Your Stay",
        "inquiry_cta": "Reserve Room",
        "entities": [
            {
                "key": "rooms",
                "label": "Rooms & Suites",
                "singular": "Room",
                "description": "Available guest rooms, suites, and nightly rates",
                "primary_field": "title",
                "secondary_field": "category",
                "price_field": "price",
                "status_options": ["Available", "Reserved", "Maintenance"],
                "seed_items": [
                    {"id": "rm-1", "title": "Deluxe King Suite", "category": "Suite", "description": "Ocean view, king bed, private balcony, complimentary breakfast.", "price": 240.0, "status": "Available"},
                    {"id": "rm-2", "title": "Executive Twin Room", "category": "Standard", "description": "Two queen beds, high-speed Wi-Fi, ergonomic workspace.", "price": 165.0, "status": "Available"},
                    {"id": "rm-3", "title": "Garden Villa", "category": "Villa", "description": "Private plunge pool, living lounge, up to 4 guests.", "price": 380.0, "status": "Available"},
                ],
            },
            {
                "key": "amenities",
                "label": "Amenities & Services",
                "singular": "Amenity",
                "description": "On-site dining, spa, and concierge experiences",
                "primary_field": "title",
                "secondary_field": "category",
                "status_options": ["Included", "Bookable", "Seasonal"],
                "seed_items": [
                    {"id": "am-1", "title": "Rooftop Infinity Pool & Spa", "category": "Wellness", "description": "Open daily 07:00-22:00 for all registered guests.", "status": "Included"},
                    {"id": "am-2", "title": "Airport Chauffeur Transfer", "category": "Concierge", "description": "Private sedan pickup arranged upon reservation.", "status": "Bookable"},
                ],
            },
        ],
    },
    {
        "keywords": ["gym", "fitness", "workout", "trainer", "crossfit", "yoga", "pilates", "membership"],
        "domain": "Fitness & Gym Management",
        "accent": "emerald",
        "has_cart": False,
        "has_booking": True,
        "inquiry_title": "Join or Book a Trial Class",
        "inquiry_cta": "Request Membership / Trial",
        "entities": [
            {
                "key": "classes",
                "label": "Classes & Training",
                "singular": "Class",
                "description": "Group fitness sessions and personal training programs",
                "primary_field": "title",
                "secondary_field": "category",
                "price_field": "price",
                "status_options": ["Open", "Few Spots Left", "Full"],
                "seed_items": [
                    {"id": "cl-1", "title": "HIIT Strength & Conditioning", "category": "Strength", "description": "45-minute coach-led metabolic circuit.", "price": 25.0, "status": "Open"},
                    {"id": "cl-2", "title": "Morning Vinyasa Yoga", "category": "Mobility", "description": "Guided flexibility, breathwork, and core balance.", "price": 20.0, "status": "Open"},
                    {"id": "cl-3", "title": "1-on-1 Personal Coaching", "category": "Personal Training", "description": "Customized workout and nutrition plan.", "price": 75.0, "status": "Few Spots Left"},
                ],
            },
            {
                "key": "memberships",
                "label": "Membership Plans",
                "singular": "Plan",
                "description": "Monthly and annual gym access tiers",
                "primary_field": "title",
                "secondary_field": "category",
                "price_field": "price",
                "status_options": ["Active", "Popular", "Limited"],
                "seed_items": [
                    {"id": "mb-1", "title": "All-Access Monthly", "category": "Monthly", "description": "24/7 gym floor, locker rooms, and 4 group classes/mo.", "price": 59.0, "status": "Popular"},
                    {"id": "mb-2", "title": "Pro Athlete Unlimited", "category": "Unlimited", "description": "Unlimited classes, sauna access, and quarterly body scan.", "price": 99.0, "status": "Active"},
                ],
            },
        ],
    },
    {
        "keywords": ["real estate", "property", "properties", "apartment", "housing", "realtor", "lease", "rental", "homes"],
        "domain": "Real Estate & Property Platform",
        "accent": "indigo",
        "has_cart": False,
        "has_booking": True,
        "inquiry_title": "Schedule a Property Viewing",
        "inquiry_cta": "Request Viewing",
        "entities": [
            {
                "key": "properties",
                "label": "Property Listings",
                "singular": "Property",
                "description": "Residential and commercial listings for sale or lease",
                "primary_field": "title",
                "secondary_field": "category",
                "price_field": "price",
                "status_options": ["For Sale", "For Rent", "Under Offer"],
                "seed_items": [
                    {"id": "pr-1", "title": "Skyline 3BR Penthouse", "category": "Residential", "description": "2,150 sq ft, panoramic terrace, 2 parking bays.", "price": 685000.0, "status": "For Sale"},
                    {"id": "pr-2", "title": "Oakridge Family Home", "category": "House", "description": "4BR / 3BA landscaped yard near top-rated schools.", "price": 520000.0, "status": "For Sale"},
                    {"id": "pr-3", "title": "Downtown Studio Loft", "category": "Apartment", "description": "Modern open-plan loft steps from transit.", "price": 2100.0, "status": "For Rent"},
                ],
            },
        ],
    },
    {
        "keywords": ["travel", "tour", "tours", "flight", "vacation", "itinerary", "agency", "destination", "trip"],
        "domain": "Travel Agency & Tour Booking",
        "accent": "sky",
        "has_cart": True,
        "has_booking": True,
        "inquiry_title": "Plan Your Custom Trip",
        "inquiry_cta": "Request Itinerary & Quote",
        "entities": [
            {
                "key": "packages",
                "label": "Tour Packages",
                "singular": "Package",
                "description": "Curated destinations, flights, and guided experiences",
                "primary_field": "title",
                "secondary_field": "category",
                "price_field": "price",
                "status_options": ["Available", "Best Seller", "Limited Dates"],
                "seed_items": [
                    {"id": "pk-1", "title": "Kyoto & Tokyo Cultural Explorer (7 Days)", "category": "Asia", "description": "Boutique stays, bullet train pass, and guided temple tours.", "price": 1890.0, "status": "Best Seller"},
                    {"id": "pk-2", "title": "Amalfi Coast Escape (5 Days)", "category": "Europe", "description": "Cliffside hotel, boat excursion, and local culinary walk.", "price": 1650.0, "status": "Available"},
                    {"id": "pk-3", "title": "Swiss Alps Scenic Rail (6 Days)", "category": "Adventure", "description": "Glacier Express first-class pass and alpine chalet stay.", "price": 2150.0, "status": "Limited Dates"},
                ],
            },
        ],
    },
    {
        "keywords": ["event", "events", "wedding", "conference", "ticket", "venue", "festival"],
        "domain": "Event Management & Ticketing",
        "accent": "rose",
        "has_cart": True,
        "has_booking": True,
        "inquiry_title": "Book an Event or Venue",
        "inquiry_cta": "Submit Event Inquiry",
        "entities": [
            {
                "key": "events",
                "label": "Upcoming Events",
                "singular": "Event",
                "description": "Conferences, workshops, and live experiences",
                "primary_field": "title",
                "secondary_field": "category",
                "price_field": "price",
                "status_options": ["On Sale", "VIP Available", "Sold Out"],
                "seed_items": [
                    {"id": "ev-1", "title": "Global Tech Founders Summit", "category": "Conference", "description": "2-day keynote stage, startup expo, and networking gala.", "price": 299.0, "status": "On Sale"},
                    {"id": "ev-2", "title": "Design Systems Workshop", "category": "Workshop", "description": "Full-day hands-on session with industry leads.", "price": 149.0, "status": "VIP Available"},
                ],
            },
        ],
    },
    {
        "keywords": ["salon", "beauty", "spa", "hair", "makeup", "barber", "skincare", "wellness"],
        "domain": "Salon & Beauty Studio",
        "accent": "rose",
        "has_cart": False,
        "has_booking": True,
        "inquiry_title": "Book a Salon Appointment",
        "inquiry_cta": "Confirm Appointment",
        "entities": [
            {
                "key": "services",
                "label": "Beauty Services",
                "singular": "Service",
                "description": "Hair styling, skincare, and signature treatments",
                "primary_field": "title",
                "secondary_field": "category",
                "price_field": "price",
                "status_options": ["Available", "Popular", "By Request"],
                "seed_items": [
                    {"id": "sv-1", "title": "Precision Cut & Blowout", "category": "Hair", "description": "Consultation, wash, tailored cut, and styling.", "price": 65.0, "status": "Popular"},
                    {"id": "sv-2", "title": "Botanical Glow Facial", "category": "Skincare", "description": "60-minute deep hydration and LED therapy.", "price": 95.0, "status": "Available"},
                    {"id": "sv-3", "title": "Balayage & Gloss Treatment", "category": "Color", "description": "Custom hand-painted highlights and bond repair.", "price": 160.0, "status": "Available"},
                ],
            },
        ],
    },
    {
        "keywords": ["saas", "software", "platform", "analytics", "api", "cloud", "subscription", "automation"],
        "domain": "SaaS Product Platform",
        "accent": "indigo",
        "has_cart": False,
        "has_booking": True,
        "inquiry_title": "Request a Live Demo",
        "inquiry_cta": "Book Product Demo",
        "entities": [
            {
                "key": "plans",
                "label": "Plans & Capabilities",
                "singular": "Plan",
                "description": "Subscription tiers, platform features, and SLA guarantees",
                "primary_field": "title",
                "secondary_field": "category",
                "price_field": "price",
                "status_options": ["Active", "Most Popular", "Enterprise"],
                "seed_items": [
                    {"id": "pl-1", "title": "Starter Cloud", "category": "Pricing", "description": "Up to 5 team members, 50k API calls/mo, email support.", "price": 29.0, "status": "Active"},
                    {"id": "pl-2", "title": "Growth Pro", "category": "Pricing", "description": "25 seats, 1M API calls/mo, SSO & audit logs.", "price": 99.0, "status": "Most Popular"},
                    {"id": "pl-3", "title": "Enterprise Dedicated", "category": "Pricing", "description": "Unlimited seats, custom SLA, VPC peering.", "price": 399.0, "status": "Enterprise"},
                ],
            },
        ],
    },
    {
        "keywords": ["job", "jobs", "job portal", "career", "careers", "hiring", "recruit", "candidate"],
        "domain": "Job Portal & Recruiting",
        "accent": "sky",
        "has_cart": False,
        "has_booking": True,
        "inquiry_title": "Submit Application / Post a Role",
        "inquiry_cta": "Submit Application",
        "entities": [
            {
                "key": "jobs",
                "label": "Open Positions",
                "singular": "Job",
                "description": "Active roles across engineering, product, and operations",
                "primary_field": "title",
                "secondary_field": "category",
                "status_options": ["Open", "Urgent", "Closed"],
                "seed_items": [
                    {"id": "jb-1", "title": "Senior Full-Stack Engineer", "category": "Engineering", "description": "Remote — Python, FastAPI, React, distributed systems.", "status": "Open"},
                    {"id": "jb-2", "title": "Product Designer", "category": "Design", "description": "Hybrid — Design systems, prototyping, user research.", "status": "Urgent"},
                ],
            },
        ],
    },
]


def _extract_entities_from_plan(
    project_name: str,
    domain: str,
    description: str,
    project_plan: Dict[str, Any],
) -> List[BlueprintEntity]:
    """
    Build entities from AI-analyzed modules & architecture database_entities first,
    then enrich with domain hints, or synthesize cleanly for any unseen domain.
    """
    entities: List[BlueprintEntity] = []
    seen_keys: set[str] = set()

    analysis = project_plan.get("analysis") or {}
    functional = analysis.get("functional") or {}
    arch = project_plan.get("architecture") or {}

    # 1. Check domain hint starter entities if relevant
    combined = f"{domain} {project_plan.get('category', '')} {description}".lower()
    matched_hint: Optional[Dict[str, Any]] = None
    for hint in _DOMAIN_HINTS:
        if any(re.search(rf"(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])", combined) for kw in hint["keywords"]):
            matched_hint = hint
            break

    if matched_hint:
        for ent_dict in matched_hint["entities"]:
            ent = BlueprintEntity(**ent_dict)
            entities.append(ent)
            seen_keys.add(ent.key)

    # 2. Incorporate AI-analyzed database_entities / functional modules not yet covered
    for db_ent in arch.get("database_entities") or []:
        if not isinstance(db_ent, dict):
            continue
        raw_name = (db_ent.get("name") or "").strip()
        if not raw_name or raw_name.lower() in ("user", "users", "admin", "audit", "inquiry", "inquiries"):
            continue
        key = _slug_key(raw_name)
        if key in seen_keys or len(entities) >= 3:
            continue
        seen_keys.add(key)
        singular = _singularize(raw_name.title())
        entities.append(
            BlueprintEntity(
                key=key,
                label=raw_name.title(),
                singular=singular,
                description=db_ent.get("description") or f"Manage {raw_name.lower()} records.",
                seed_items=[
                    {
                        "id": f"{key[:3]}-1",
                        "title": f"Featured {singular} 1",
                        "category": "Primary",
                        "description": db_ent.get("description") or f"Sample {singular.lower()} entry for {project_name}.",
                        "status": "Active",
                    },
                    {
                        "id": f"{key[:3]}-2",
                        "title": f"Standard {singular} 2",
                        "category": "General",
                        "description": f"Configured {singular.lower()} item ready for management.",
                        "status": "Active",
                    },
                ],
            )
        )

    for mod in functional.get("modules") or []:
        if len(entities) >= 3:
            break
        mod_name = (mod.get("name") if isinstance(mod, dict) else str(mod)).strip()
        if not mod_name:
            continue
        if any(skip in mod_name.lower() for skip in ("auth", "login", "admin", "dashboard", "contact", "notification", "user")):
            continue
        key = _slug_key(mod_name)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        mod_desc = (mod.get("description") if isinstance(mod, dict) else "") or f"{mod_name} offerings and records."
        feats = (mod.get("features") if isinstance(mod, dict) else []) or []
        singular = _singularize(mod_name)
        seed_items = []
        if feats:
            for idx, feat in enumerate(feats[:3], start=1):
                seed_items.append({
                    "id": f"{key[:3]}-{idx}",
                    "title": str(feat)[:80],
                    "category": mod_name,
                    "description": mod_desc,
                    "status": "Active",
                })
        else:
            seed_items.append({
                "id": f"{key[:3]}-1",
                "title": f"{mod_name} Overview",
                "category": "Core",
                "description": mod_desc,
                "status": "Active",
            })
        entities.append(
            BlueprintEntity(
                key=key,
                label=mod_name,
                singular=singular,
                description=mod_desc,
                seed_items=seed_items,
            )
        )

    # 3. Universal fallback for completely unseen custom prompts with no modules yet
    if not entities:
        clean_domain = domain or project_plan.get("category") or project_name or "Services"
        entities.append(
            BlueprintEntity(
                key="offerings",
                label="Services & Offerings",
                singular="Offering",
                description=f"Core offerings and packages for {project_name} ({clean_domain}).",
                primary_field="title",
                secondary_field="category",
                price_field="price",
                status_options=["Active", "Featured", "Draft"],
                seed_items=[
                    {"id": "off-1", "title": f"{clean_domain} — Standard Package", "category": "Core Services", "description": f"Tailored {clean_domain.lower()} engagement for individuals and teams.", "price": 150.0, "status": "Featured"},
                    {"id": "off-2", "title": f"{clean_domain} — Consultation", "category": "Advisory", "description": "One-on-one planning session and custom scope assessment.", "price": 75.0, "status": "Active"},
                    {"id": "off-3", "title": f"{clean_domain} — Enterprise Plan", "category": "Enterprise", "description": "Dedicated support, SLA, and custom integrations.", "price": 450.0, "status": "Active"},
                ],
            )
        )

    return entities[:3]


def build_blueprint(project_name: str, project_plan: Optional[Dict[str, Any]] = None) -> WebsiteBlueprint:
    """Construct a domain-tailored WebsiteBlueprint from project_plan."""
    plan = project_plan or {}
    analysis = plan.get("analysis") or {}
    pinfo = analysis.get("project_info") or {}
    functional = analysis.get("functional") or {}

    name = (project_name or pinfo.get("project_name") or "Custom Business App").strip()
    description = (plan.get("original_description") or pinfo.get("description") or f"{name} web platform").strip()
    category = (plan.get("category") or pinfo.get("category") or "").strip()
    domain = (pinfo.get("domain") or category or "").strip()

    combined = f"{domain} {category} {description}".lower()
    matched_hint: Optional[Dict[str, Any]] = None
    for hint in _DOMAIN_HINTS:
        if any(re.search(rf"(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])", combined) for kw in hint["keywords"]):
            matched_hint = hint
            break

    if not domain or domain.lower() in ("general", "general business software", "custom", "other"):
        domain = matched_hint["domain"] if matched_hint else (category or f"{name} Studio")

    accent = matched_hint["accent"] if matched_hint else "indigo"
    has_cart = bool(
        (matched_hint and matched_hint.get("has_cart"))
        or any(k in combined for k in ("cart", "order", "ordering", "checkout", "ticket", "buy"))
    )
    has_booking = bool(
        (matched_hint and matched_hint.get("has_booking"))
        or any(k in combined for k in ("book", "booking", "reserv", "appoint", "schedule", "demo", "admission", "apply"))
    )
    inquiry_title = (matched_hint["inquiry_title"] if matched_hint else ("Book & Connect" if has_booking else "Contact & Inquiries"))
    inquiry_cta = (matched_hint["inquiry_cta"] if matched_hint else ("Confirm Request" if has_booking else "Send Message"))

    entities = _extract_entities_from_plan(name, domain, description, plan)

    pages: List[BlueprintPage] = [BlueprintPage(id="home", title="Home", kind="home")]
    for ent in entities:
        pages.append(BlueprintPage(id=ent.key, title=ent.label, entity_key=ent.key, kind="catalog"))
    pages.append(BlueprintPage(id="inquiry", title=inquiry_title, kind="inquiry"))
    pages.append(BlueprintPage(id="admin", title="Admin Portal", kind="admin"))

    hero_subtitle = pinfo.get("description") or description
    if len(hero_subtitle) > 220:
        hero_subtitle = hero_subtitle[:217].rstrip() + "..."

    return WebsiteBlueprint(
        business_name=name,
        business_domain=domain,
        tagline=f"{domain} — Powered by BizForge AI",
        hero_title=name,
        hero_subtitle=hero_subtitle,
        accent_color=accent,
        has_cart=has_cart,
        has_booking=has_booking,
        inquiry_title=inquiry_title,
        inquiry_cta=inquiry_cta,
        entities=entities,
        pages=pages,
        requested_features=list(functional.get("requested_features") or [])[:12],
        user_roles=list(functional.get("user_roles") or ["Visitor", "Admin"]),
        workflows=list(functional.get("workflows") or [])[:8],
    )


# ---------------------------------------------------------------------------
# Full-Stack Code Generator
# ---------------------------------------------------------------------------

def generate_project_files(
    project_name: str = "Custom Business App",
    project_plan: Optional[Dict[str, Any]] = None,
) -> Dict[str, str]:
    """Generate a complete FastAPI + React + Vite + Tailwind CSS project from a dynamic blueprint."""
    bp = build_blueprint(project_name, project_plan)
    bp_json = json.dumps(bp.model_dump(), indent=2, ensure_ascii=False)

    seed_collections: Dict[str, List[Dict[str, Any]]] = {
        ent.key: ent.seed_items for ent in bp.entities
    }
    seed_collections["inquiries"] = [
        {
            "id": "inq-1",
            "name": "Alex Morgan",
            "email": "alex@example.com",
            "topic": f"{bp.business_domain} Inquiry",
            "details": f"Interested in learning more about {bp.business_name}.",
            "preferred_date": "2026-12-05",
            "status": "New",
            "created_at": "2026-11-28T10:00:00Z",
        }
    ]
    seed_json_py = json.dumps(seed_collections, indent=4, ensure_ascii=False)

    primary_entity = bp.entities[0]
    files: Dict[str, str] = {}

    # ------------------------------------------------------------------
    # Backend Files
    # ------------------------------------------------------------------
    files["backend/requirements.txt"] = "\n".join([
        "fastapi==0.115.5",
        "uvicorn[standard]==0.32.1",
        "pydantic==2.10.2",
        "pydantic-settings==2.6.1",
        "httpx==0.28.0",
        "python-dotenv==1.0.1",
        "pytest==8.3.3",
        "pytest-asyncio==0.24.0",
        "",
    ])

    files["backend/app/__init__.py"] = ""
    files["backend/app/core/__init__.py"] = ""
    files["backend/app/api/__init__.py"] = ""
    files["backend/app/api/routes/__init__.py"] = ""
    files["backend/app/models/__init__.py"] = ""

    files["backend/app/core/config.py"] = f'''from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = {json.dumps(bp.business_name)}
    business_domain: str = {json.dumps(bp.business_domain)}
    jwt_secret: str = "bizforge-generated-secret-key-2026"
    jwt_algorithm: str = "HS256"
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:5180", "http://127.0.0.1:5180"]


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
'''

    files["backend/app/core/security.py"] = '''import base64
import hashlib
import hmac
import json
import time
from typing import Any, Dict, Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.core.config import settings

security_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    salt = "bizforge-salt"
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100000)
    return base64.b64encode(dk).decode()


def verify_password(password: str, hashed: str) -> bool:
    return hmac.compare_digest(hash_password(password), hashed)


def create_access_token(data: Dict[str, Any], expires_seconds: int = 86400) -> str:
    header = base64.urlsafe_b64encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode()).rstrip(b"=").decode()
    payload = {**data, "exp": int(time.time()) + expires_seconds}
    body = base64.urlsafe_b64encode(json.dumps(payload).encode()).rstrip(b"=").decode()
    sig = hmac.new(settings.jwt_secret.encode(), f"{header}.{body}".encode(), hashlib.sha256).digest()
    sig_b64 = base64.urlsafe_b64encode(sig).rstrip(b"=").decode()
    return f"{header}.{body}.{sig_b64}"


def decode_token(token: str) -> Optional[Dict[str, Any]]:
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None
        header, body, sig = parts
        expected = hmac.new(settings.jwt_secret.encode(), f"{header}.{body}".encode(), hashlib.sha256).digest()
        expected_b64 = base64.urlsafe_b64encode(expected).rstrip(b"=").decode()
        if not hmac.compare_digest(sig, expected_b64):
            return None
        padded = body + "=" * (-len(body) % 4)
        data = json.loads(base64.urlsafe_b64decode(padded).decode())
        if data.get("exp", 0) < time.time():
            return None
        return data
    except Exception:
        return None


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security_scheme)) -> Dict[str, Any]:
    if not credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    payload = decode_token(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    return payload
'''

    files["backend/app/core/database.py"] = f'''import json
import os
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
from app.core.security import hash_password

STORE_FILE = Path(__file__).resolve().parent.parent.parent / "data" / "app_store.json"

DOMAIN_COLLECTIONS = {seed_json_py}

DEFAULT_SEED: Dict[str, Any] = {{
    "users": [
        {{
            "id": "u-admin",
            "email": "admin@example.com",
            "name": "Administrator",
            "password_hash": hash_password("admin123"),
            "role": "admin",
        }}
    ],
    **DOMAIN_COLLECTIONS,
}}


class DocumentStore:
    def __init__(self, file_path: Path = STORE_FILE):
        self.file_path = file_path
        self._lock = threading.Lock()
        self._ensure_storage()

    def _ensure_storage(self) -> None:
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.file_path.exists():
            self._write_raw(DEFAULT_SEED)

    def _read_raw(self) -> Dict[str, Any]:
        with self._lock:
            try:
                if not self.file_path.exists():
                    return json.loads(json.dumps(DEFAULT_SEED))
                with open(self.file_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return json.loads(json.dumps(DEFAULT_SEED))

    def _write_raw(self, data: Dict[str, Any]) -> None:
        with self._lock:
            temp_file = self.file_path.with_suffix(".tmp")
            with open(temp_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            for attempt in range(5):
                try:
                    os.replace(temp_file, self.file_path)
                    break
                except (PermissionError, OSError):
                    if attempt == 4:
                        with open(self.file_path, "w", encoding="utf-8") as f:
                            json.dump(data, f, indent=2, ensure_ascii=False)
                        break
                    time.sleep(0.05 * (attempt + 1))

    def find_all(self, collection: str) -> List[Dict[str, Any]]:
        return self._read_raw().get(collection, [])

    def find_one(self, collection: str, key: str, value: Any) -> Optional[Dict[str, Any]]:
        for item in self.find_all(collection):
            if item.get(key) == value:
                return item
        return None

    def insert(self, collection: str, item: Dict[str, Any]) -> Dict[str, Any]:
        data = self._read_raw()
        col = data.setdefault(collection, [])
        col.append(item)
        self._write_raw(data)
        return item

    def update(self, collection: str, key: str, value: Any, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        data = self._read_raw()
        col = data.get(collection, [])
        for item in col:
            if item.get(key) == value:
                item.update(updates)
                self._write_raw(data)
                return item
        return None

    def delete(self, collection: str, key: str, value: Any) -> bool:
        data = self._read_raw()
        col = data.get(collection, [])
        orig_len = len(col)
        data[collection] = [item for item in col if item.get(key) != value]
        if len(data[collection]) < orig_len:
            self._write_raw(data)
            return True
        return False


db = DocumentStore()
'''

    files["backend/app/models/schemas.py"] = '''from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    email: str
    password: str


class RecordCreate(BaseModel):
    title: str = Field(..., min_length=1)
    category: str = "General"
    description: str = ""
    price: Optional[float] = None
    status: str = "Active"


class RecordUpdate(BaseModel):
    title: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    status: Optional[str] = None


class InquiryCreate(BaseModel):
    name: str = Field(..., min_length=1)
    email: str = Field(..., min_length=3)
    topic: str = Field(..., min_length=1)
    details: str = Field(..., min_length=1)
    preferred_date: str = ""
    items: List[Dict[str, Any]] = Field(default_factory=list)
    total_amount: Optional[float] = None


class InquiryStatusUpdate(BaseModel):
    status: str
'''

    files["backend/app/api/routes/auth.py"] = '''from fastapi import APIRouter, Depends, HTTPException, status
from app.core.database import db
from app.core.security import create_access_token, get_current_user, verify_password
from app.models.schemas import LoginRequest

router = APIRouter()


@router.post("/login")
def login(payload: LoginRequest):
    user = db.find_one("users", "email", payload.email)
    if not user or not verify_password(payload.password, user.get("password_hash", "")):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    token = create_access_token({"sub": user["id"], "email": user["email"], "role": user["role"]})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {"id": user["id"], "email": user["email"], "name": user["name"], "role": user["role"]},
    }


@router.get("/me")
def me(user: dict = Depends(get_current_user)):
    stored = db.find_one("users", "id", user.get("sub"))
    if not stored:
        raise HTTPException(status_code=404, detail="User not found")
    return {"id": stored["id"], "email": stored["email"], "name": stored["name"], "role": stored["role"]}
'''

    allowed_entities_py = json.dumps([e.key for e in bp.entities])
    files["backend/app/api/routes/records.py"] = f'''import json
import uuid
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from app.core.database import db
from app.core.security import get_current_user
from app.models.schemas import InquiryCreate, InquiryStatusUpdate, RecordCreate, RecordUpdate

router = APIRouter()

BLUEPRINT = json.loads({json.dumps(bp_json)})
ALLOWED_ENTITIES = set({allowed_entities_py})


def _validate_entity(entity: str) -> str:
    if entity not in ALLOWED_ENTITIES:
        raise HTTPException(status_code=404, detail=f"Unknown collection '{{entity}}'")
    return entity


@router.get("/blueprint")
def get_blueprint():
    return BLUEPRINT


@router.get("/records/{{entity}}")
def list_records(entity: str, q: Optional[str] = None, category: Optional[str] = None):
    _validate_entity(entity)
    items = db.find_all(entity)
    if category and category.lower() != "all":
        items = [i for i in items if str(i.get("category", "")).lower() == category.lower()]
    if q:
        needle = q.lower().strip()
        items = [
            i for i in items
            if needle in str(i.get("title", "")).lower()
            or needle in str(i.get("description", "")).lower()
            or needle in str(i.get("category", "")).lower()
        ]
    return items


@router.post("/records/{{entity}}")
def create_record(entity: str, payload: RecordCreate, user: dict = Depends(get_current_user)):
    _validate_entity(entity)
    item = payload.model_dump()
    item["id"] = f"{{entity[:3]}}-{{str(uuid.uuid4())[:8]}}"
    return db.insert(entity, item)


@router.put("/records/{{entity}}/{{item_id}}")
def update_record(entity: str, item_id: str, payload: RecordUpdate, user: dict = Depends(get_current_user)):
    _validate_entity(entity)
    updates = {{k: v for k, v in payload.model_dump().items() if v is not None}}
    updated = db.update(entity, "id", item_id, updates)
    if not updated:
        raise HTTPException(status_code=404, detail="Record not found")
    return updated


@router.delete("/records/{{entity}}/{{item_id}}")
def delete_record(entity: str, item_id: str, user: dict = Depends(get_current_user)):
    _validate_entity(entity)
    if not db.delete(entity, "id", item_id):
        raise HTTPException(status_code=404, detail="Record not found")
    return {{"status": "success", "message": "Deleted"}}


@router.post("/inquiries")
def submit_inquiry(payload: InquiryCreate):
    if "@" not in payload.email:
        raise HTTPException(status_code=400, detail="Valid email address is required")
    record = payload.model_dump()
    record["id"] = "inq-" + str(uuid.uuid4())[:8]
    record["status"] = "New"
    record["created_at"] = datetime.now(timezone.utc).isoformat()
    return db.insert("inquiries", record)


@router.get("/inquiries")
def list_inquiries(user: dict = Depends(get_current_user)):
    items = db.find_all("inquiries")
    return sorted(items, key=lambda x: x.get("created_at", ""), reverse=True)


@router.patch("/inquiries/{{inquiry_id}}")
def update_inquiry_status(inquiry_id: str, payload: InquiryStatusUpdate, user: dict = Depends(get_current_user)):
    updated = db.update("inquiries", "id", inquiry_id, {{"status": payload.status}})
    if not updated:
        raise HTTPException(status_code=404, detail="Inquiry not found")
    return updated


@router.get("/dashboard/stats")
def dashboard_stats(user: dict = Depends(get_current_user)):
    entity_counts = {{key: len(db.find_all(key)) for key in ALLOWED_ENTITIES}}
    inquiries = db.find_all("inquiries")
    return {{
        "total_records": sum(entity_counts.values()),
        "entity_counts": entity_counts,
        "total_inquiries": len(inquiries),
        "open_inquiries": sum(1 for i in inquiries if i.get("status") == "New"),
    }}
'''

    files["backend/app/main.py"] = '''from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.core.config import settings
from app.api.routes import auth, records

app = FastAPI(title=settings.app_name, version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=r"^https?://(localhost|127\\.0\\.0\\.1)(:[0-9]+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth", tags=["Auth"])
app.include_router(records.router, prefix="/api", tags=["Domain Records"])


@app.get("/api/health")
def health():
    return {
        "status": "success",
        "message": f"{settings.app_name} backend is running",
        "domain": settings.business_domain,
    }


_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if _DIST.exists():
    app.mount("/assets", StaticFiles(directory=str(_DIST / "assets")), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        return FileResponse(str(_DIST / "index.html"))
'''

    files["backend/tests/__init__.py"] = ""
    files["backend/tests/test_api.py"] = f'''import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app


@pytest.mark.asyncio
async def test_health():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.get("/api/health")
        assert res.status_code == 200
        assert res.json()["status"] == "success"


@pytest.mark.asyncio
async def test_blueprint_and_records_crud():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        bp_res = await client.get("/api/blueprint")
        assert bp_res.status_code == 200
        assert bp_res.json()["business_name"] == {json.dumps(bp.business_name)}

        rec_res = await client.get("/api/records/{primary_entity.key}")
        assert rec_res.status_code == 200
        assert len(rec_res.json()) >= 1


@pytest.mark.asyncio
async def test_inquiry_submission():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.post(
            "/api/inquiries",
            json={{
                "name": "Test Customer",
                "email": "customer@example.com",
                "topic": "Booking / General Inquiry",
                "details": "Please share availability and details.",
                "preferred_date": "2026-12-10",
            }},
        )
        assert res.status_code == 200
        assert res.json()["email"] == "customer@example.com"
'''

    # ------------------------------------------------------------------
    # Frontend Files (React 19 + Vite + Tailwind CSS)
    # ------------------------------------------------------------------
    files["frontend/package.json"] = json.dumps({
        "name": f"{_slug_key(bp.business_name).replace('_', '-')}-frontend",
        "private": True,
        "version": "1.0.0",
        "type": "module",
        "scripts": {
            "dev": "vite --port 5180",
            "build": "vite build",
            "preview": "vite preview --port 5180",
        },
        "dependencies": {
            "react": "^19.0.0",
            "react-dom": "^19.0.0",
        },
        "devDependencies": {
            "@tailwindcss/vite": "^4.0.0",
            "@vitejs/plugin-react": "^4.3.0",
            "tailwindcss": "^4.0.0",
            "vite": "^6.0.0",
        },
    }, indent=2)

    files["frontend/index.html"] = f'''<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>{bp.business_name} — {bp.business_domain}</title>
  </head>
  <body class="bg-slate-50 text-slate-900 antialiased">
    <div id="root"></div>
    <script type="module" src="/src/main.jsx"></script>
  </body>
</html>
'''

    files["frontend/vite.config.js"] = '''import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';

export default defineConfig({
  plugins: [react(), tailwindcss()],
});
'''

    files["frontend/src/index.css"] = '@import "tailwindcss";\n'

    files["frontend/src/main.jsx"] = '''import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import './index.css';
import App from './App.jsx';

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
'''

    files["frontend/src/services/api.js"] = '''const BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8010/api';

function getAuthHeader() {
  const token = localStorage.getItem('token');
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function apiCall(endpoint, options = {}) {
  const headers = { 'Content-Type': 'application/json', ...getAuthHeader(), ...options.headers };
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
  login: (email, password) => apiCall('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),
  getMe: () => apiCall('/auth/me'),
  getBlueprint: () => apiCall('/blueprint'),
  getRecords: (entity, q = '', category = 'All') => {
    const params = new URLSearchParams();
    if (q) params.set('q', q);
    if (category && category !== 'All') params.set('category', category);
    const qs = params.toString();
    return apiCall(`/records/${entity}${qs ? `?${qs}` : ''}`);
  },
  createRecord: (entity, data) => apiCall(`/records/${entity}`, { method: 'POST', body: JSON.stringify(data) }),
  updateRecord: (entity, id, data) => apiCall(`/records/${entity}/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteRecord: (entity, id) => apiCall(`/records/${entity}/${id}`, { method: 'DELETE' }),
  submitInquiry: (data) => apiCall('/inquiries', { method: 'POST', body: JSON.stringify(data) }),
  getInquiries: () => apiCall('/inquiries'),
  updateInquiryStatus: (id, status) => apiCall(`/inquiries/${id}`, { method: 'PATCH', body: JSON.stringify({ status }) }),
  getStats: () => apiCall('/dashboard/stats'),
};
'''

    # Build App.jsx with clean static blueprint fallback + live API sync
    files["frontend/src/App.jsx"] = f'''import {{ useState, useEffect, useMemo }} from 'react';
import {{ api }} from './services/api';

const INITIAL_BLUEPRINT = {bp_json};

export default function App() {{
  const [blueprint, setBlueprint] = useState(INITIAL_BLUEPRINT);
  const [view, setView] = useState('home');
  const [user, setUser] = useState(null);
  const [recordsByEntity, setRecordsByEntity] = useState({{}});
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('All');
  const [cart, setCart] = useState([]);
  const [inquiries, setInquiries] = useState([]);
  const [stats, setStats] = useState(null);

  const [inquiryForm, setInquiryForm] = useState({{
    name: '',
    email: '',
    topic: INITIAL_BLUEPRINT.inquiry_title || 'General Inquiry',
    details: '',
    preferred_date: '',
  }});
  const [inquiryStatus, setInquiryStatus] = useState(null);
  const [loginForm, setLoginForm] = useState({{ email: 'admin@example.com', password: 'admin123' }});
  const [loginError, setLoginError] = useState(null);

  const [adminEntity, setAdminEntity] = useState(INITIAL_BLUEPRINT.entities[0]?.key || 'offerings');
  const [newItem, setNewItem] = useState({{ title: '', category: 'General', description: '', price: '', status: 'Active' }});
  const [editingId, setEditingId] = useState(null);
  const [adminMsg, setAdminMsg] = useState(null);

  async function loadPublicData(bpData) {{
    const activeBp = bpData || blueprint;
    const entries = await Promise.all(
      (activeBp.entities || []).map(async (ent) => {{
        const res = await api.getRecords(ent.key);
        return [ent.key, res.data || []];
      }})
    );
    setRecordsByEntity(Object.fromEntries(entries));
  }}

  useEffect(() => {{
    async function init() {{
      const bpRes = await api.getBlueprint();
      const activeBp = bpRes.data || INITIAL_BLUEPRINT;
      if (bpRes.data) setBlueprint(bpRes.data);
      await loadPublicData(activeBp);
      const token = localStorage.getItem('token');
      if (token) {{
        const meRes = await api.getMe();
        if (meRes.data) setUser(meRes.data);
      }}
    }}
    init();
  }}, []);

  useEffect(() => {{
    if (view === 'admin' && user) {{
      Promise.all([api.getInquiries(), api.getStats()]).then(([iRes, sRes]) => {{
        if (iRes.data) setInquiries(iRes.data);
        if (sRes.data) setStats(sRes.data);
      }});
    }}
  }}, [view, user]);

  const activeCatalogEntity = useMemo(
    () => (blueprint.entities || []).find((e) => e.key === view) || null,
    [blueprint, view]
  );

  const filteredItems = useMemo(() => {{
    if (!activeCatalogEntity) return [];
    const list = recordsByEntity[activeCatalogEntity.key] || [];
    return list.filter((item) => {{
      const catMatch = selectedCategory === 'All' || String(item.category || '').toLowerCase() === selectedCategory.toLowerCase();
      const q = searchQuery.trim().toLowerCase();
      const qMatch =
        !q ||
        String(item.title || '').toLowerCase().includes(q) ||
        String(item.description || '').toLowerCase().includes(q) ||
        String(item.category || '').toLowerCase().includes(q);
      return catMatch && qMatch;
    }});
  }}, [activeCatalogEntity, recordsByEntity, selectedCategory, searchQuery]);

  const categories = useMemo(() => {{
    if (!activeCatalogEntity) return ['All'];
    const list = recordsByEntity[activeCatalogEntity.key] || [];
    const unique = Array.from(new Set(list.map((i) => i.category).filter(Boolean)));
    return ['All', ...unique];
  }}, [activeCatalogEntity, recordsByEntity]);

  const cartTotal = useMemo(
    () => cart.reduce((sum, item) => sum + (Number(item.price || 0) * item.qty), 0),
    [cart]
  );

  function addToCart(item) {{
    setCart((prev) => {{
      const existing = prev.find((c) => c.id === item.id);
      if (existing) {{
        return prev.map((c) => (c.id === item.id ? {{ ...c, qty: c.qty + 1 }} : c));
      }}
      return [...prev, {{ ...item, qty: 1 }}];
    }});
  }}

  async function handleSubmitInquiry(e) {{
    e.preventDefault();
    setInquiryStatus({{ type: 'info', text: 'Submitting...' }});
    const payload = {{
      ...inquiryForm,
      items: cart.map((c) => ({{ id: c.id, title: c.title, qty: c.qty, price: c.price || 0 }})),
      total_amount: cart.length > 0 ? cartTotal : null,
    }};
    const res = await api.submitInquiry(payload);
    if (res.error) {{
      setInquiryStatus({{ type: 'error', text: res.error }});
    }} else {{
      setInquiryStatus({{ type: 'success', text: 'Submitted and saved! Our team has received your request.' }});
      setInquiryForm({{ ...inquiryForm, name: '', email: '', details: '', preferred_date: '' }});
      setCart([]);
    }}
  }}

  async function handleLogin(e) {{
    e.preventDefault();
    setLoginError(null);
    const res = await api.login(loginForm.email, loginForm.password);
    if (res.error) {{
      setLoginError(res.error);
    }} else {{
      localStorage.setItem('token', res.data.access_token);
      setUser(res.data.user);
      setView('admin');
    }}
  }}

  function handleLogout() {{
    localStorage.removeItem('token');
    setUser(null);
    setView('home');
  }}

  async function handleSaveRecord(e) {{
    e.preventDefault();
    setAdminMsg(null);
    const payload = {{
      title: newItem.title,
      category: newItem.category || 'General',
      description: newItem.description,
      price: newItem.price !== '' ? Number(newItem.price) : null,
      status: newItem.status || 'Active',
    }};
    const res = editingId
      ? await api.updateRecord(adminEntity, editingId, payload)
      : await api.createRecord(adminEntity, payload);
    if (res.error) {{
      setAdminMsg(`Error: ${{res.error}}`);
      return;
    }}
    setNewItem({{ title: '', category: 'General', description: '', price: '', status: 'Active' }});
    setEditingId(null);
    setAdminMsg(editingId ? 'Record updated.' : 'Record created.');
    await loadPublicData();
    const sRes = await api.getStats();
    if (sRes.data) setStats(sRes.data);
  }}

  async function handleDeleteRecord(entityKey, id) {{
    const res = await api.deleteRecord(entityKey, id);
    if (!res.error) {{
      await loadPublicData();
      const sRes = await api.getStats();
      if (sRes.data) setStats(sRes.data);
    }}
  }}

  async function handleInquiryStatus(id, status) {{
    const res = await api.updateInquiryStatus(id, status);
    if (!res.error) {{
      setInquiries((prev) => prev.map((i) => (i.id === id ? {{ ...i, status }} : i)));
    }}
  }}

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 flex flex-col font-sans">
      <header className="sticky top-0 z-40 bg-white/95 backdrop-blur border-b border-slate-200">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
          <button onClick={{() => setView('home')}} className="flex items-center gap-2.5 font-bold text-slate-900 text-lg shrink-0">
            <span className="w-8 h-8 rounded-lg bg-indigo-600 text-white flex items-center justify-center text-sm font-bold">
              {{blueprint.business_name.slice(0, 1).toUpperCase()}}
            </span>
            <span>{{blueprint.business_name}}</span>
          </button>

          <nav className="flex items-center gap-3 text-sm font-medium overflow-x-auto">
            {{(blueprint.pages || []).filter((p) => p.kind !== 'admin').map((page) => (
              <button
                key={{page.id}}
                onClick={{() => {{ setView(page.id); setSelectedCategory('All'); setSearchQuery(''); }}}}
                className={{`px-2.5 py-1.5 rounded-lg whitespace-nowrap transition-colors ${{
                  view === page.id ? 'bg-indigo-50 text-indigo-700 font-semibold' : 'text-slate-600 hover:text-indigo-600'
                }}`}}
              >
                {{page.title}}
              </button>
            ))}}
            {{blueprint.has_cart && cart.length > 0 && (
              <button
                onClick={{() => setView('inquiry')}}
                className="px-3 py-1.5 rounded-lg bg-amber-100 text-amber-900 text-xs font-bold whitespace-nowrap"
              >
                Cart ({{cart.reduce((s, c) => s + c.qty, 0)}}) · ${'{'}cartTotal.toFixed(2){'}'}
              </button>
            )}}
            {{user ? (
              <>
                <button
                  onClick={{() => setView('admin')}}
                  className={{`px-2.5 py-1.5 rounded-lg whitespace-nowrap ${{
                    view === 'admin' ? 'bg-indigo-50 text-indigo-700 font-semibold' : 'text-slate-600 hover:text-indigo-600'
                  }}`}}
                >
                  Admin
                </button>
                <button onClick={{handleLogout}} className="px-3 py-1.5 rounded-lg border border-slate-200 hover:bg-slate-100 text-xs font-semibold text-rose-600">
                  Logout
                </button>
              </>
            ) : (
              <button onClick={{() => setView('login')}} className="px-3.5 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold whitespace-nowrap">
                Admin Login
              </button>
            )}}
          </nav>
        </div>
      </header>

      <main className="flex-1">
        {{view === 'home' && (
          <div className="max-w-6xl mx-auto px-4 sm:px-6 py-12 space-y-14">
            <section className="text-center max-w-3xl mx-auto space-y-4">
              <span className="inline-block text-xs px-3 py-1 rounded-full bg-indigo-50 text-indigo-700 border border-indigo-200 font-semibold uppercase tracking-wider">
                {{blueprint.business_domain}}
              </span>
              <h1 className="text-4xl sm:text-5xl font-extrabold text-slate-900 tracking-tight">{{blueprint.hero_title}}</h1>
              <p className="text-base sm:text-lg text-slate-600 leading-relaxed">{{blueprint.hero_subtitle}}</p>
              <div className="pt-2 flex flex-wrap items-center justify-center gap-3">
                <button
                  onClick={{() => setView(blueprint.entities[0]?.key || 'inquiry')}}
                  className="px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-semibold text-sm shadow-sm"
                >
                  Explore {{blueprint.entities[0]?.label || 'Offerings'}}
                </button>
                <button
                  onClick={{() => setView('inquiry')}}
                  className="px-5 py-2.5 rounded-xl border border-slate-300 hover:bg-slate-100 text-slate-700 font-semibold text-sm"
                >
                  {{blueprint.inquiry_title}}
                </button>
              </div>
            </section>

            {{(blueprint.entities || []).map((ent) => {{
              const items = (recordsByEntity[ent.key] || []).slice(0, 3);
              return (
                <section key={{ent.key}} className="space-y-4">
                  <div className="flex items-center justify-between">
                    <div>
                      <h2 className="text-2xl font-bold text-slate-900">{{ent.label}}</h2>
                      <p className="text-xs text-slate-500">{{ent.description}}</p>
                    </div>
                    <button onClick={{() => setView(ent.key)}} className="text-xs font-semibold text-indigo-600 hover:text-indigo-800">
                      View all →
                    </button>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
                    {{items.map((item) => (
                      <div key={{item.id}} className="bg-white rounded-xl border border-slate-200 p-5 flex flex-col justify-between shadow-xs">
                        <div>
                          <div className="flex items-center justify-between gap-2 mb-2">
                            <span className="text-[11px] px-2 py-0.5 rounded bg-slate-100 text-slate-700 font-semibold">{{item.category}}</span>
                            <span className="text-[11px] px-2 py-0.5 rounded bg-emerald-50 text-emerald-700 font-semibold">{{item.status}}</span>
                          </div>
                          <h3 className="text-base font-bold text-slate-900">{{item.title}}</h3>
                          <p className="text-xs text-slate-600 mt-1.5 leading-relaxed">{{item.description}}</p>
                        </div>
                        <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between">
                          {{item.price != null ? (
                            <span className="text-sm font-bold text-slate-900">${'{'}Number(item.price).toFixed(2){'}'}</span>
                          ) : (
                            <span className="text-xs text-slate-400">{{ent.singular}}</span>
                          )}}
                          {{blueprint.has_cart && item.price != null ? (
                            <button onClick={{() => addToCart(item)}} className="px-3 py-1 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold">
                              Add to Order
                            </button>
                          ) : (
                            <button onClick={{() => setView('inquiry')}} className="text-xs font-semibold text-indigo-600 hover:text-indigo-800">
                              Inquire →
                            </button>
                          )}}
                        </div>
                      </div>
                    ))}}
                  </div>
                </section>
              );
            }})}}
          </div>
        )}}

        {{activeCatalogEntity && (
          <div className="max-w-6xl mx-auto px-4 sm:px-6 py-10 space-y-6">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <h1 className="text-2xl font-bold text-slate-900">{{activeCatalogEntity.label}}</h1>
                <p className="text-xs text-slate-500 mt-0.5">{{activeCatalogEntity.description}}</p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <input
                  type="text"
                  placeholder={{`Search ${{activeCatalogEntity.label.toLowerCase()}}...`}}
                  value={{searchQuery}}
                  onChange={{(e) => setSearchQuery(e.target.value)}}
                  className="px-3 py-1.5 border border-slate-300 rounded-lg text-sm bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
                />
                <select
                  value={{selectedCategory}}
                  onChange={{(e) => setSelectedCategory(e.target.value)}}
                  className="px-3 py-1.5 border border-slate-300 rounded-lg text-sm bg-white"
                >
                  {{categories.map((c) => (
                    <option key={{c}} value={{c}}>{{c}}</option>
                  ))}}
                </select>
              </div>
            </div>

            {{filteredItems.length === 0 ? (
              <div className="bg-white rounded-xl border border-slate-200 p-8 text-center text-sm text-slate-500">
                No matching {{activeCatalogEntity.label.toLowerCase()}} found.
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
                {{filteredItems.map((item) => (
                  <div key={{item.id}} className="bg-white rounded-xl border border-slate-200 p-5 flex flex-col justify-between shadow-xs">
                    <div>
                      <div className="flex items-center justify-between mb-2">
                        <span className="text-[11px] px-2 py-0.5 rounded bg-slate-100 text-slate-700 font-semibold">{{item.category}}</span>
                        <span className="text-[11px] px-2 py-0.5 rounded bg-emerald-50 text-emerald-700 font-semibold">{{item.status}}</span>
                      </div>
                      <h3 className="text-base font-bold text-slate-900">{{item.title}}</h3>
                      <p className="text-xs text-slate-600 mt-1.5 leading-relaxed">{{item.description}}</p>
                    </div>
                    <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between">
                      {{item.price != null ? (
                        <span className="text-sm font-bold text-slate-900">${'{'}Number(item.price).toFixed(2){'}'}</span>
                      ) : <span />}}
                      {{blueprint.has_cart && item.price != null ? (
                        <button onClick={{() => addToCart(item)}} className="px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold">
                          Add to Order
                        </button>
                      ) : (
                        <button
                          onClick={{() => {{ setInquiryForm({{ ...inquiryForm, topic: item.title }}); setView('inquiry'); }}}}
                          className="px-3 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold"
                        >
                          Select / Book
                        </button>
                      )}}
                    </div>
                  </div>
                ))}}
              </div>
            )}}
          </div>
        )}}

        {{view === 'inquiry' && (
          <div className="max-w-xl mx-auto px-4 sm:px-6 py-12">
            <div className="bg-white p-8 rounded-2xl border border-slate-200 shadow-sm space-y-5">
              <div className="text-center">
                <h1 className="text-2xl font-bold text-slate-900">{{blueprint.inquiry_title}}</h1>
                <p className="text-xs text-slate-500 mt-1">{{blueprint.business_name}} · {{blueprint.business_domain}}</p>
              </div>

              {{cart.length > 0 && (
                <div className="p-4 bg-amber-50 border border-amber-200 rounded-xl space-y-2 text-xs">
                  <div className="font-bold text-amber-900">Selected Items ({{cart.length}})</div>
                  {{cart.map((c) => (
                    <div key={{c.id}} className="flex justify-between">
                      <span>{{c.title}} × {{c.qty}}</span>
                      <span className="font-semibold">${'{'}(Number(c.price || 0) * c.qty).toFixed(2){'}'}</span>
                    </div>
                  ))}}
                  <div className="pt-2 border-t border-amber-200 flex justify-between font-bold text-sm text-amber-950">
                    <span>Total</span>
                    <span>${'{'}cartTotal.toFixed(2){'}'}</span>
                  </div>
                </div>
              )}}

              {{inquiryStatus && (
                <div className={{`p-3 rounded-lg text-xs border ${{
                  inquiryStatus.type === 'error'
                    ? 'bg-rose-50 border-rose-200 text-rose-800'
                    : inquiryStatus.type === 'success'
                      ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
                      : 'bg-blue-50 border-blue-200 text-blue-900'
                }}`}}>
                  {{inquiryStatus.text}}
                </div>
              )}}

              <form onSubmit={{handleSubmitInquiry}} className="space-y-4">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Full Name</label>
                    <input required value={{inquiryForm.name}} onChange={{(e) => setInquiryForm({{ ...inquiryForm, name: e.target.value }})}} className="w-full px-3 py-2 border rounded-lg text-sm border-slate-300" />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Email Address</label>
                    <input required type="email" value={{inquiryForm.email}} onChange={{(e) => setInquiryForm({{ ...inquiryForm, email: e.target.value }})}} className="w-full px-3 py-2 border rounded-lg text-sm border-slate-300" />
                  </div>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Topic / Selection</label>
                    <input required value={{inquiryForm.topic}} onChange={{(e) => setInquiryForm({{ ...inquiryForm, topic: e.target.value }})}} className="w-full px-3 py-2 border rounded-lg text-sm border-slate-300" />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Preferred Date (Optional)</label>
                    <input type="date" value={{inquiryForm.preferred_date}} onChange={{(e) => setInquiryForm({{ ...inquiryForm, preferred_date: e.target.value }})}} className="w-full px-3 py-2 border rounded-lg text-sm border-slate-300" />
                  </div>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Details / Notes</label>
                  <textarea required rows={{4}} value={{inquiryForm.details}} onChange={{(e) => setInquiryForm({{ ...inquiryForm, details: e.target.value }})}} className="w-full px-3 py-2 border rounded-lg text-sm border-slate-300" />
                </div>
                <button type="submit" className="w-full py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg text-sm font-semibold">
                  {{blueprint.inquiry_cta}}
                </button>
              </form>
            </div>
          </div>
        )}}

        {{view === 'admin' && user && (
          <div className="max-w-6xl mx-auto px-4 sm:px-6 py-10 space-y-8">
            <div className="flex items-center justify-between border-b border-slate-200 pb-4">
              <div>
                <h1 className="text-2xl font-bold text-slate-900">{{blueprint.business_name}} Admin Portal</h1>
                <p className="text-xs text-slate-500 mt-1">Manage {{blueprint.business_domain.toLowerCase()}} records and live customer requests.</p>
              </div>
              <span className="text-xs px-2.5 py-1 rounded-full bg-indigo-50 text-indigo-700 border border-indigo-200 font-bold uppercase">Admin</span>
            </div>

            {{stats && (
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                <div className="bg-white p-4 rounded-xl border border-slate-200">
                  <div className="text-xs text-slate-500">Total Catalog Records</div>
                  <div className="text-2xl font-bold text-slate-900 mt-1">{{stats.total_records}}</div>
                </div>
                <div className="bg-white p-4 rounded-xl border border-slate-200">
                  <div className="text-xs text-slate-500">Total Inquiries / Bookings</div>
                  <div className="text-2xl font-bold text-slate-900 mt-1">{{stats.total_inquiries}}</div>
                </div>
                <div className="bg-white p-4 rounded-xl border border-slate-200">
                  <div className="text-xs text-slate-500">Open Requests</div>
                  <div className="text-2xl font-bold text-indigo-600 mt-1">{{stats.open_inquiries}}</div>
                </div>
                <div className="bg-white p-4 rounded-xl border border-slate-200">
                  <div className="text-xs text-slate-500">Collections</div>
                  <div className="text-2xl font-bold text-slate-900 mt-1">{{blueprint.entities.length}}</div>
                </div>
              </div>
            )}}

            <div className="bg-white rounded-xl border border-slate-200 p-6 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h2 className="text-base font-bold text-slate-900">Manage Records</h2>
                <select value={{adminEntity}} onChange={{(e) => {{ setAdminEntity(e.target.value); setEditingId(null); }}}} className="px-3 py-1.5 border border-slate-300 rounded-lg text-sm">
                  {{blueprint.entities.map((e) => (
                    <option key={{e.key}} value={{e.key}}>{{e.label}}</option>
                  ))}}
                </select>
              </div>
              {{adminMsg && <div className="p-2.5 bg-indigo-50 border border-indigo-200 text-indigo-900 text-xs rounded-lg">{{adminMsg}}</div>}}
              <form onSubmit={{handleSaveRecord}} className="grid grid-cols-1 sm:grid-cols-5 gap-3">
                <input required placeholder="Title" value={{newItem.title}} onChange={{(e) => setNewItem({{ ...newItem, title: e.target.value }})}} className="px-3 py-2 border rounded-lg text-xs border-slate-300" />
                <input placeholder="Category" value={{newItem.category}} onChange={{(e) => setNewItem({{ ...newItem, category: e.target.value }})}} className="px-3 py-2 border rounded-lg text-xs border-slate-300" />
                <input placeholder="Description" value={{newItem.description}} onChange={{(e) => setNewItem({{ ...newItem, description: e.target.value }})}} className="px-3 py-2 border rounded-lg text-xs border-slate-300" />
                <input type="number" step="0.01" placeholder="Price (optional)" value={{newItem.price}} onChange={{(e) => setNewItem({{ ...newItem, price: e.target.value }})}} className="px-3 py-2 border rounded-lg text-xs border-slate-300" />
                <button type="submit" className="px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg text-xs font-semibold">
                  {{editingId ? 'Save Changes' : 'Add Record'}}
                </button>
              </form>
              <div className="divide-y divide-slate-100">
                {{(recordsByEntity[adminEntity] || []).map((item) => (
                  <div key={{item.id}} className="py-2.5 flex items-center justify-between gap-4 text-xs">
                    <div>
                      <span className="font-bold text-slate-900">{{item.title}}</span>
                      <span className="text-slate-400 ml-2">({{item.category}})</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <button
                        onClick={{() => {{ setEditingId(item.id); setNewItem({{ title: item.title, category: item.category || '', description: item.description || '', price: item.price ?? '', status: item.status || 'Active' }}); }}}}
                        className="px-2.5 py-1 rounded border border-slate-200 hover:bg-slate-50"
                      >
                        Edit
                      </button>
                      <button onClick={{() => handleDeleteRecord(adminEntity, item.id)}} className="px-2.5 py-1 rounded border border-rose-200 text-rose-600 hover:bg-rose-50">
                        Delete
                      </button>
                    </div>
                  </div>
                ))}}
              </div>
            </div>

            <div className="bg-white rounded-xl border border-slate-200 p-6 space-y-4">
              <h2 className="text-base font-bold text-slate-900">Inbound Requests & Bookings ({{inquiries.length}})</h2>
              {{inquiries.length === 0 ? (
                <p className="text-xs text-slate-400">No submissions received yet.</p>
              ) : (
                <div className="divide-y divide-slate-100">
                  {{inquiries.map((inq) => (
                    <div key={{inq.id}} className="py-3 flex items-start justify-between gap-4 text-xs">
                      <div>
                        <div className="font-bold text-slate-900">{{inq.name}} · <span className="font-normal text-slate-500">{{inq.email}}</span></div>
                        <div className="font-semibold text-indigo-700 mt-0.5">{{inq.topic}} {{inq.preferred_date ? `(${{inq.preferred_date}})` : ''}}</div>
                        <div className="text-slate-600 mt-1">{{inq.details}}</div>
                      </div>
                      <select
                        value={{inq.status || 'New'}}
                        onChange={{(e) => handleInquiryStatus(inq.id, e.target.value)}}
                        className="px-2 py-1 border border-slate-200 rounded text-xs"
                      >
                        <option value="New">New</option>
                        <option value="Confirmed">Confirmed</option>
                        <option value="Resolved">Resolved</option>
                      </select>
                    </div>
                  ))}}
                </div>
              )}}
            </div>
          </div>
        )}}

        {{view === 'login' && (
          <div className="max-w-md mx-auto my-20 p-8 bg-white rounded-2xl border border-slate-200 shadow-md">
            <h2 className="text-xl font-bold text-slate-900 text-center mb-1">{{blueprint.business_name}} Admin</h2>
            <p className="text-xs text-slate-400 text-center mb-6">Sign in to manage records and inquiries</p>
            {{loginError && <div className="p-3 bg-rose-50 border border-rose-200 text-rose-800 text-xs rounded-lg mb-4">{{loginError}}</div>}}
            <form onSubmit={{handleLogin}} className="space-y-4 text-xs">
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Email</label>
                <input required type="email" value={{loginForm.email}} onChange={{(e) => setLoginForm({{ ...loginForm, email: e.target.value }})}} className="w-full px-3 py-2 border rounded-lg border-slate-300 text-sm" />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Password</label>
                <input required type="password" value={{loginForm.password}} onChange={{(e) => setLoginForm({{ ...loginForm, password: e.target.value }})}} className="w-full px-3 py-2 border rounded-lg border-slate-300 text-sm" />
              </div>
              <button type="submit" className="w-full py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg text-sm font-semibold">Sign In</button>
            </form>
          </div>
        )}}
      </main>

      <footer className="border-t border-slate-200 bg-white py-6 text-center text-xs text-slate-500">
        <p>© 2026 {{blueprint.business_name}} · {{blueprint.business_domain}}. Generated by BizForge AI.</p>
      </footer>
    </div>
  );
}}
'''

    files["README.md"] = f'''# {bp.business_name}

**Domain:** {bp.business_domain}  
Generated dynamically by **BizForge AI Universal Website Generation Engine**.

## Pages & Collections
- Pages: {", ".join(p.title for p in bp.pages)}
- Collections: {", ".join(e.label for e in bp.entities)} + Inquiries

## Quick Start
```bash
# Backend
cd backend
uvicorn app.main:app --host 127.0.0.1 --port 8010

# Frontend
cd frontend
npm install && npm run dev
```
'''

    return files
