# Embeddable Widget & Lead-Capture Platform

A multi-tenant embeddable widget and lead-capture platform built for the FlyRank Backend AI Engineering Capstone.

The platform allows authenticated customers to create widgets, generate a one-line embed script, place it on any external website, collect submissions, enrich visitor data, protect the public endpoint from abuse, and monitor results through a dashboard.

---

## Features

### Authentication

* JWT-based authentication
* User registration and login
* Protected admin APIs

### Widget Management

Authenticated users can:

* Create widgets
* List their widgets
* View widget details
* Update widgets
* Delete widgets
* Generate embed snippets

Tenant isolation is implemented so users can only access their own widgets.

### Embeddable Widget

Customers receive a simple script:

```html
<script src="http://localhost:8000/widget.js?id=WIDGET_ID"></script>
```

The script:

* Loads widget configuration from the backend
* Renders the widget on external websites
* Displays a lead capture form
* Sends submissions to the backend

---

## Public Submission System

The public submission endpoint provides:

* CORS support
* Input validation
* Proper HTTP status codes
* Submission storage
* Spam protection
* Rate limiting

Protection mechanisms:

* Rate limiting per IP + Widget
* Honeypot spam detection

---

## Geo Enrichment

Visitor IP addresses are enriched using a provider fallback chain.

Flow:

```
Provider 1
    ↓
Provider 2
    ↓
Provider 3
```

If one provider fails, the system automatically continues with the next provider.

Mock providers are included to test fallback behavior.

---

## Safe Side Effects

After a successful submission:

* Confirmation webhook/email attempt is executed

If the side effect fails:

* The submission is still stored
* The API request succeeds

---

## Dashboard

Authenticated users can view:

* Total submissions
* Submissions per widget
* Recent submissions
* Visitor geo information

---

# Technology Stack

Backend:

* Python 3.12
* FastAPI
* SQLAlchemy
* PostgreSQL
* Pydantic
* JWT Authentication

Frontend:

* HTML
* CSS
* Vanilla JavaScript

Testing:

* Pytest

Infrastructure:

* Docker
* Docker Compose

---

# Project Structure

```
flyrank-widget-platform/

├── app/
│   ├── auth/
│   ├── widgets/
│   ├── submissions/
│   ├── dashboard/
│   ├── services/
│   ├── repositories/
│   ├── models/
│   ├── schemas/
│   ├── middleware/
│   ├── utils/
│   └── tests/
│
├── static/
│   └── widget.js
│
├── customer-site/
│   └── index.html
│
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── pytest.ini
├── .env.example
└── README.md
```

---

# Running the Project

## Requirements

Install:

* Docker
* Docker Compose

---

## Environment Setup

Create an environment file:

```bash
cp .env.example .env
```

Update values if needed.

---

## Start Application

Run:

```bash
docker compose up
```

The application will start with:

* FastAPI backend
* PostgreSQL database

---

# API Endpoints

## Authentication

Register:

```
POST /auth/register
```

Login:

```
POST /auth/login
```

---

## Widgets

Create widget:

```
POST /widgets
```

List widgets:

```
GET /widgets
```

Get widget:

```
GET /widgets/{id}
```

Update widget:

```
PUT /widgets/{id}
```

Delete widget:

```
DELETE /widgets/{id}
```

Generate embed snippet:

```
GET /widgets/{id}/embed
```

---

## Public Widget Delivery

Get widget configuration:

```
GET /widgets/{id}/config
```

Public JavaScript:

```
GET /widget.js
```

---

## Submissions

Submit lead:

```
POST /submissions
```

---

# Testing

Run:

```bash
pytest
```

Tests include:

* Authentication
* Widget CRUD
* Tenant isolation
* CORS preflight
* Validation failures
* Oversized payload rejection
* Rate limiting
* Geo provider fallback
* Provider failure handling
* Public config endpoint

---

# Demo

A demo customer website is included:

```
customer-site/index.html
```

The demo shows how an external website can embed the widget using the generated script.

Test flow:

1. Start the backend.
2. Open the customer site.
3. Load the widget.
4. Submit a form.
5. Verify the submission appears in the dashboard.
6. Test rate limiting and geo fallback behavior.

---

# Architecture

```
Customer Website
        |
        |
 <script src="widget.js">
        |
        v
Widget Config API
        |
        v
Widget Renderer
        |
        v
Submission API
        |
        +--> Validation
        |
        +--> Rate Limiting
        |
        +--> Spam Protection
        |
        +--> Geo Enrichment
        |
        +--> Database
        |
        +--> Safe Side Effect
        |
        v
Dashboard
```

---

# Docker Services

Docker Compose starts:

```
app
 |
 |-- FastAPI
 |
postgres
 |
 |-- PostgreSQL Database
```

---

# Capstone Requirements Completed

✅ JWT Authentication
✅ Tenant-isolated widget CRUD
✅ Embed snippet generation
✅ Public widget.js
✅ Cached configuration endpoint
✅ CORS-enabled submission endpoint
✅ Input validation
✅ Rate limiting
✅ Spam protection
✅ Geo fallback chain
✅ Safe side effects
✅ Dashboard statistics
✅ Docker support
✅ Automated tests
✅ Documentation
