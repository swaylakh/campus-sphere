# Campus Sphere

Campus Sphere is a campus management platform for **BITS Pilani K K Birla Goa
Campus**. It lets students manage course enrollments, view hostel and room
assignments, join clubs, and register for events, with an administrative tier
for staff.

## Features

- **Authentication**: Registration, login, JWT sessions with refresh, logout
  with token revocation, and profile/password management
- **Courses**: Browse and search the semester's courses with their
  instructor-in-charge, enrol and unenrol, view course details and enrolled
  students; admins can create, edit and bulk enrol/unenrol
- **Hostels**: All 22 campus hostels (DH1-6, AH1-9, CH1-7). Students see the
  room they have been allocated; allocation itself is done by the
  administration, which can create hostels, add rooms in bulk and assign or
  remove students. Hostels are single-gender -- CH3 through CH7 house women --
  and allocation is enforced accordingly
- **Clubs**: Browse and search clubs, join and leave, view members and their
  roles; club leaders can edit their club and add members, admins can create and
  delete clubs
- **Events**: Browse upcoming events (and past ones on request), register and
  unregister, view participants; club members and admins can create and edit
  events and mark attendance

> Earlier versions of this README also advertised a Friends system and a Chat
> system. Neither was ever reachable from the UI, and both have been removed
> from the codebase.

## Technology Stack

### Backend
- **Django 4.2** with **Django REST Framework**
- **MySQL** (via `mysqlclient` and Django's built-in MySQL backend)
- **JWT** authentication via `djangorestframework-simplejwt`, with refresh-token
  blacklisting

### Frontend
- **React 18** with **Material-UI**
- **Axios** for API calls, **React Router** for navigation
- **Context API** for auth state

### Tooling
- **Docker** / **Docker Compose** for development and deployment
- **GitHub Actions** CI running both test suites, a missing-migration check and
  the production build

## Project Structure

```
├── backend/                # Django project
│   ├── api/
│   │   ├── models/         # Data models
│   │   ├── serializers/    # DRF serializers
│   │   ├── views/          # API views
│   │   ├── migrations/     # Schema history (version-controlled)
│   │   ├── management/     # seed_demo, createmaintainer, wait_for_db
│   │   └── tests/          # API test suite
│   └── campus_sphere/      # Settings and URL config
├── frontend/               # React app
│   └── src/
│       ├── components/     # Shared UI (Header, Footer, Navbar, guards)
│       ├── context/        # AuthContext
│       ├── pages/          # Page components and their tests
│       └── services/       # API service layer
├── docker-compose.yml      # Development stack
└── docker-compose.prod.yml # Production stack (gunicorn + nginx)
```

See `project-structure.md` for the full tree.

## Getting Started

### Option A: Docker (quickest)

```bash
git clone https://github.com/ShahVraj27/campus-sphere.git
cd campus-sphere
docker compose up --build
```

Then load some demo data:

```bash
docker compose exec backend python manage.py seed_demo
```

- Frontend: http://localhost:3000
- API: http://localhost:8000/api
- Admin: http://localhost:8000/admin

### Option B: Run the services directly

#### Prerequisites
- Python 3.11+
- Node.js 18+
- A MySQL 8 (or MariaDB) server

#### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

`mysqlclient` builds against the MySQL client headers. On Debian/Ubuntu:
`sudo apt-get install default-libmysqlclient-dev pkg-config`.

Create the database:

```sql
CREATE DATABASE campus_sphere CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'campus_user'@'localhost' IDENTIFIED BY 'campus_password';
GRANT ALL PRIVILEGES ON campus_sphere.* TO 'campus_user'@'localhost';
FLUSH PRIVILEGES;
```

Create `backend/.env` by copying `backend/.env.example`, then fill it in. **One
`KEY=value` per line** — a single-line `.env` parses as one variable and silently
falls back to defaults for everything else.

```bash
python manage.py migrate
python manage.py seed_demo        # optional demo data
python manage.py createsuperuser  # creates a 'developer' account
python manage.py runserver
```

#### Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm start
```

### Demo accounts

`seed_demo` loads BITS Goa data: all 22 hostels, the 34 CSIS courses from the
Semester 1 2026-27 tentative course allotment (with their instructors), the
campus clubs and festivals, 11 students and 15 events (a mix of past and
future). All accounts share the password `campus123`:

| Role | ID number | |
|---|---|---|
| Developer | `DEV001` | |
| Maintainer | `MAINT001` | |
| Student (male) | `2023A7PS0368G` | Swayam Lakhotia |
| Student (female) | `2023A7PS0512G` | Ananya Iyer |

Log in with the **ID number**, not the email. The two student accounts differ in
gender so you can see the hostel eligibility rule take effect.

Re-run with `--flush` to reset: `python manage.py seed_demo --flush`.

## API Endpoints

### Authentication
- `POST /api/auth/register/` — Register a new user
- `POST /api/auth/token/` — Obtain JWT tokens
- `POST /api/auth/token/refresh/` — Refresh an access token
- `POST /api/auth/logout/` — Blacklist a refresh token

### Users
- `GET /api/users/` — List all users *(admin only)*
- `POST /api/users/` — Create a user *(admin only)*
- `GET /api/users/me/` — Current user's profile
- `PUT|PATCH /api/users/update_me/` — Update own profile or password
- `GET|PUT|PATCH|DELETE /api/users/<id_no>/` — Self or admin only

### Courses
- `GET /api/courses/`, `GET /api/courses/<id>/`
- `GET /api/courses/<id>/students/`
- `POST /api/courses/<id>/enroll/` · `POST /api/courses/<id>/unenroll/`
- `POST /api/courses/<id>/bulk_enroll/` · `bulk_unenroll/` *(admin only)*
- `GET /api/enrollments/` — scoped to the requesting user unless admin

### Hostels
- `GET /api/hostels/`, `GET /api/hostels/<id>/`
- `GET /api/hostels/my_hostel/` — current assignment (404 if unassigned)
- `GET /api/hostels/<id>/rooms/` · `GET /api/hostels/<id>/residents/`
- `POST /api/hostels/<id>/assign/` · `POST /api/hostels/<id>/unassign/` — both
  take `user_id` and are *(admin only)*: students do not allocate their own rooms
- `POST /api/hostels/<id>/bulk_assign/` · `create_rooms/` *(admin only)*
- `GET /api/rooms/`, `GET /api/rooms/<id>/occupants/`, `GET /api/occupancies/`

### Clubs
- `GET /api/clubs/`, `GET /api/clubs/<name>/`
- `GET|POST /api/clubs/<name>/members/` — POST adds a member *(leaders/admins)*
- `POST /api/clubs/<name>/join/` · `POST /api/clubs/<name>/leave/`
- `GET /api/club-memberships/my_clubs/`

### Events
- `GET /api/events/` — future events by default; `?include_past=true`,
  `?club=<name>`, `?from_date=`, `?to_date=`
- `GET /api/events/<id>/` · `GET /api/events/<id>/participants/`
- `POST /api/events/<id>/register/` · `POST /api/events/<id>/unregister/`
- `GET /api/event-participations/my_events/`
- `PATCH /api/event-participations/<id>/` — mark attendance *(club members/admins)*

## User Roles and Permissions

The split is between **owning** the catalogue and **operating** it.

| | Developer | Maintainer | Student |
|---|---|---|---|
| Create / edit / delete courses, hostels, rooms, clubs | ✅ | — | — |
| Create user accounts, delete users | ✅ | — | — |
| Create and edit events (staff side) | ✅ | — | — |
| Approve course applications | ✅ | ✅ | — |
| Approve club join requests | ✅ | ✅ | — |
| Allocate and end hostel room allocations | ✅ | ✅ | — |
| Bulk enrol / unenrol students | ✅ | ✅ | — |
| Apply for courses, clubs and events | — | — | ✅ |

- **Developer** — Django superuser, and the only role that can change the
  catalogue itself or manage accounts. Create with `createsuperuser`.
- **Maintainer** — operates what already exists: approvals, enrolment and room
  allocation. Creates nothing. Create with
  `python manage.py createmaintainer <id_no>`.
- **Regular user** — edits only their own profile, applies for courses and
  clubs, and registers for events. Hostel rooms are allocated to them.

Staff accounts are administrative: a developer or maintainer is never enrolled
in a course, admitted to a club, or given a hostel room.

**Club leaders** are a separate, non-staff authority. The leader or coordinator
of a club approves its join requests, edits the club, adds members, creates its
events and can transfer leadership -- none of which requires a staff account.

## Database Schema

- **User** — ID number (primary key), name, email, password, user type, gender
- **Course** / **Enrollment** — courses (with instructor-in-charge, CDC/elective
  type and any cross-listed code) and who is enrolled in them
- **Hostel** / **Room** / **Occupancy** — accommodation. Each hostel houses one
  gender and rejects students of the other. A user may hold many occupancy rows
  over time but only one active (`to_date IS NULL`) at once
- **Club** / **ClubMembership** — clubs (keyed by name) and their members/roles
- **Event** / **EventParticipation** — club events, registrations and attendance

## Testing

```bash
cd backend && python manage.py test api    # 105 tests, runs on SQLite
cd frontend && CI=true npm test            # 48 tests
```

The backend suite needs no MySQL server: `settings.py` switches to an in-memory
SQLite database whenever `test` is on the command line.

## Deployment

### Docker

```bash
docker compose -f docker-compose.prod.yml up --build -d
docker compose -f docker-compose.prod.yml exec backend python manage.py createsuperuser
```

Migrations and `collectstatic` run automatically on start. Supply
`SECRET_KEY`, `DB_PASSWORD`, `DB_ROOT_PASSWORD`, `ALLOWED_HOSTS`,
`CORS_ALLOWED_ORIGINS` and `REACT_APP_API_URL` via a `.env` file next to
`docker-compose.prod.yml`. This serves gunicorn on :8000 and the built frontend
through nginx on :80.

Note `REACT_APP_API_URL` is inlined at **build** time by Create React App, so
changing it requires rebuilding the frontend image.

### Manual

1. Provision MySQL and set the environment variables above
2. `python manage.py migrate && python manage.py collectstatic`
3. Serve with `gunicorn campus_sphere.wsgi:application` behind nginx
4. `npm run build` in `frontend/` and serve `build/` as static files

## Contributing

1. Create a feature branch: `git checkout -b feature-name`
2. Make your changes and add tests
3. Confirm both suites pass, then open a pull request — CI runs them on every PR

## Acknowledgements

- Swayam Lakhotia (2023A7PS0368G)
- Siddhant Kedia (2023A7PS0375G)
- Jayant Choudhary (2023A7PS0404G)
- Vraj Shah (2023A7PS0478G)
- Tejas Singh Sodhi (2023A7PS0363G)
- Arnav Adivi (2023A7PS0466G)