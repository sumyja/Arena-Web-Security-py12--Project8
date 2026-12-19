# Workshop Registration Portal (Project 8)

**Author:** [Chadni]

A Django web application backed by SQLite where visitors can browse and search workshops, view details, submit public registrations with automatically generated `REG-XXXXXXXX` references, and look up their registration status. Staff manage workshops and application statuses through Django Admin.

## Features

- **Workshop Catalog (`/`)**: Displays 3 workshops per page with registration status (`Open` / `Closed`), case-insensitive search across both workshop titles and codes, preserved search queries across pages, `Previous`/`Next` pagination, empty-result feedback, and an `All workshops` reset link.
- **Workshop Details (`/workshops/<pk>/`)**: Shows full workshop information, returns HTTP 404 for unknown IDs, links open workshops to `/register/?workshop=<pk>`, and displays a closed notice when registration is closed.
- **Public Registration (`/register/`)**: Server-validated `ModelForm` accepting `full_name`, `email`, `phone`, `workshop`, and optional `message`, rejecting closed workshops with clear errors, retaining entered values on validation failures, generating unique 12-character `REG-XXXXXXXX` IDs, and redirecting to a refresh-safe confirmation page (`/register/success/<registration_id>/`).
- **Status Lookup (`/registration-status/`)**: Case-insensitive `REG-XXXXXXXX` lookup displaying registration ID, workshop title, live status (`Pending`, `Confirmed`, `Cancelled`), and submission timestamp, with clear feedback for empty, malformed, or unknown references.
- **Django Admin (`/admin/`)**: Configured `WorkshopAdmin` (with inline registrations) and `RegistrationAdmin` (list display, search, filters, editable status, and read-only `registration_id` and `submitted_at`).

## Project Structure

- `workshop_portal/` - Django project configuration (`settings.py`, `urls.py`, `wsgi.py`).
- `workshops/` - Application models, migrations, admin config, forms, views, URLs, templates, static CSS, management seed command, and tests.
- `manage.py` - Django CLI entry point.
- `db.sqlite3` - Pre-seeded SQLite database with demonstration workshops and registrations.
- `requirements.txt` - Python package dependencies (`Django>=5.1,<6.0`).

## Setup Instructions

1. Navigate to the project folder:
   ```bash
   cd project8
   ```
2. (Optional) Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   # Windows
   .venv\Scripts\activate
   # macOS/Linux
   source .venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Apply migrations (and seed demonstration data if starting from an empty database):
   ```bash
   python manage.py migrate
   python manage.py seed_data --with-admin
   ```

## Run Instructions

Start the local development server:

```bash
python manage.py runserver
```

Then open `http://127.0.0.1:8000/` in your browser.

### Demo Admin Credentials
- **Admin URL**: `http://127.0.0.1:8000/admin/`
- **Username**: `admin`
- **Password**: `admin123`

## Route List

| Method | Route | Name | Purpose |
| --- | --- | --- | --- |
| `GET` | `/` | `workshops:catalog` | Workshop catalog, search, and pagination |
| `GET` | `/?q=python&page=2` | `workshops:catalog` | Paginated search example |
| `GET` | `/workshops/<int:pk>/` | `workshops:detail` | Workshop details page |
| `GET` | `/register/` | `workshops:register` | Empty public registration form |
| `GET` | `/register/?workshop=3` | `workshops:register` | Registration form with workshop preselected |
| `POST` | `/register/` | `workshops:register` | Validate and save registration |
| `GET` | `/register/success/<str:registration_id>/` | `workshops:register_success` | Registration confirmation page |
| `GET` | `/registration-status/` | `workshops:registration_status` | Empty status lookup form |
| `POST` | `/registration-status/` | `workshops:registration_status` | Validate reference and display status |
| `GET` | `/admin/` | `admin:index` | Django admin entry point |

## Running Tests

```bash
python manage.py test -v 2
```
