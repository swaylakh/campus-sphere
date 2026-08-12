# Campus Sphere Project Structure

Generated from the actual tree. Build output, `node_modules/`, `venv/` and
`__pycache__/` are omitted.

## Backend (Django)

```
backend/
├── campus_sphere/             # Django project package
│   ├── __init__.py
│   ├── asgi.py
│   ├── settings.py            # Settings; switches to SQLite for tests
│   ├── urls.py                # Root URL config
│   └── wsgi.py
├── api/                       # The single API app
│   ├── __init__.py
│   ├── admin.py               # Admin registrations for all 9 models
│   ├── urls.py                # DRF router + auth routes
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py            # Custom user, keyed by ID number
│   │   ├── course.py          # Course, Enrollment
│   │   ├── hostel.py          # Hostel, Room, Occupancy
│   │   ├── club.py            # Club, ClubMembership
│   │   └── event.py           # Event, EventParticipation
│   ├── serializers/
│   │   ├── __init__.py
│   │   ├── user_serializers.py
│   │   ├── course_serializers.py
│   │   ├── hostel_serializers.py
│   │   ├── club_serializers.py
│   │   └── event_serializers.py
│   ├── views/
│   │   ├── __init__.py
│   │   ├── user_views.py      # Users, registration, logout
│   │   ├── course_views.py
│   │   ├── hostel_views.py
│   │   ├── club_views.py
│   │   └── event_views.py
│   ├── migrations/
│   │   ├── __init__.py
│   │   ├── 0001_initial.py
│   │   └── 0002_revamp_schema.py
│   ├── management/commands/
│   │   ├── seed_demo.py       # Demo data for local development
│   │   ├── createmaintainer.py
│   │   └── wait_for_db.py     # Used by docker-compose
│   └── tests/
│       ├── base.py            # Shared fixtures
│       ├── test_auth.py
│       ├── test_permissions.py
│       ├── test_courses.py
│       ├── test_hostels.py
│       ├── test_clubs.py
│       └── test_events.py
├── Dockerfile
├── manage.py
├── requirements.txt
├── .env.example
└── .env                       # Local only, gitignored
```

## Frontend (React)

```
frontend/
├── public/
│   ├── index.html
│   └── manifest.json
├── src/
│   ├── index.js               # Entry point; mounts Router + providers
│   ├── App.js                 # Routes, layout, error boundary
│   ├── theme.js               # MUI theme
│   ├── setupTests.js
│   ├── testUtils.js           # Render helpers and API fixtures
│   ├── assets/
│   │   └── image.png
│   ├── components/common/
│   │   ├── Header.js
│   │   ├── Footer.js
│   │   ├── Navbar.js
│   │   ├── ProtectedRoute.js  # Supports adminRequired
│   │   └── ErrorBoundary.js
│   ├── context/
│   │   └── AuthContext.js     # Auth state, tokens, role helpers
│   ├── pages/
│   │   ├── Home.js            # Dashboard
│   │   ├── Login.js
│   │   ├── Register.js
│   │   ├── Profile.js
│   │   ├── NotFound.js
│   │   ├── Courses.js
│   │   ├── CourseDetail.js
│   │   ├── Hostels.js
│   │   ├── HostelDetail.js
│   │   ├── Clubs.js
│   │   ├── ClubDetail.js
│   │   ├── Events.js
│   │   ├── EventDetail.js
│   │   └── __tests__/         # Page tests
│   └── services/
│       ├── api.js             # Axios instance, auth + refresh interceptors
│       ├── user.service.js
│       ├── course.service.js
│       ├── hostel.service.js
│       ├── club.service.js
│       ├── event.service.js
│       └── __tests__/
├── Dockerfile                 # development / build / production targets
├── nginx.conf                 # SPA fallback for the production image
├── package.json
├── package-lock.json
└── .env.example
```

## Repository root

```
├── .github/workflows/ci.yml   # Both test suites, migration check, build
├── docker-compose.yml         # Development stack
├── docker-compose.prod.yml    # gunicorn + nginx stack
├── README.md
└── project-structure.md
```

## Routes

| Path | Component | Access |
|---|---|---|
| `/login`, `/register` | Login, Register | Public |
| `/` | Home | Authenticated |
| `/profile` | Profile | Authenticated |
| `/courses`, `/courses/:courseId` | Courses, CourseDetail | Authenticated |
| `/hostels`, `/hostels/:hostelId` | Hostels, HostelDetail | Authenticated |
| `/clubs`, `/clubs/:clubName` | Clubs, ClubDetail | Authenticated |
| `/events`, `/events/:eventId` | Events, EventDetail | Authenticated |
| `*` | NotFound | Public |

Admin-only capabilities are conditional controls inside these pages, gated on
`isAdmin()` in the UI and enforced server-side.
