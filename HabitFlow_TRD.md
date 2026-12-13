# TECHNICAL REQUIREMENTS DOCUMENT (TRD)

# HabitFlow – Smart Habit & Productivity Tracker

**Version:** 1.0  
**Document Type:** Technical Requirements Document  
**Primary Backend Language:** Python  
**Backend Framework:** Django + Django REST Framework  
**Frontend:** React + TypeScript  
**Database:** PostgreSQL  
**Platform:** Responsive Web Application + Progressive Web App (PWA)  
**Status:** Proposed  
**Related Document:** HabitFlow_PRD.md

---

# 1. Introduction

## 1.1 Purpose

This Technical Requirements Document (TRD) defines the technical architecture, implementation approach, database design, API contracts, security controls, integrations, testing strategy, and deployment requirements for HabitFlow.

The document translates the product requirements into an implementation blueprint for the development team.

## 1.2 Product Summary

HabitFlow is a cross-platform habit tracking and productivity application. It enables users to manage habits, track goals, record focus sessions, use timers, maintain journals, review analytics, and receive reminders.

The application will use a Python-based backend and a responsive frontend. Users will access the same account and synchronized data from supported desktop and mobile browsers.

## 1.3 Technical Goals

- Build a modular and maintainable Python backend.
- Provide secure REST APIs.
- Support mobile and desktop layouts through a responsive PWA.
- Store user data reliably in PostgreSQL.
- Synchronize data across authenticated devices.
- Calculate timer durations accurately.
- Support offline access to selected features.
- Allow future modules to be added without redesigning the entire system.
- Provide automated tests and repeatable deployment.

## 1.4 Scope

This TRD covers:

- System architecture.
- Technology stack.
- Backend application structure.
- Frontend structure.
- Database schema.
- API specifications.
- Authentication and authorization.
- Timer implementation.
- Habit and streak calculations.
- Analytics processing.
- Notifications and background jobs.
- PWA and synchronization.
- Security requirements.
- Testing.
- Deployment and monitoring.

AI coaching, social accountability, and advanced gamification are designed as optional extensions. The core application must work without an AI provider or social features.

---

# 2. Technology Stack

## 2.1 Recommended Stack

| Layer | Technology | Responsibility |
|---|---|---|
| Programming language | Python 3.12+ | Backend development |
| Backend framework | Django 5.x | Application framework |
| REST API | Django REST Framework | API endpoints and serialization |
| Frontend | React | User interface |
| Frontend language | TypeScript | Type-safe frontend code |
| Styling | Tailwind CSS | Responsive UI styling |
| Database | PostgreSQL | Persistent application data |
| Cache / broker | Redis | Caching and task queue broker |
| Background tasks | Celery | Reminders and scheduled processing |
| API documentation | drf-spectacular | OpenAPI schema and API docs |
| Testing | pytest, pytest-django | Automated backend testing |
| Frontend testing | Vitest, React Testing Library | UI and component tests |
| Browser testing | Playwright | End-to-end testing |
| Charts | Recharts | Analytics visualizations |
| PWA | Service Worker, Web App Manifest | Installability and offline shell |
| Containerization | Docker | Consistent development and deployment |
| Version control | Git and GitHub | Source control |
| Web server | Nginx or managed platform ingress | Reverse proxy and static delivery |

**Version policy:** Pin exact dependency versions in the project's lock or requirements files. Confirm framework compatibility before upgrading major versions.

## 2.2 Python Dependencies

Suggested backend packages:

```text
Django
djangorestframework
psycopg[binary]
django-cors-headers
django-filter
djangorestframework-simplejwt
drf-spectacular
celery
redis
django-celery-beat
django-celery-results
Pillow
python-dotenv
gunicorn
whitenoise
pytest
pytest-django
coverage
```

Optional packages:

```text
django-allauth       # Optional social authentication
sentry-sdk           # Error monitoring
openai               # Optional AI integration
```

Use a maintained package version compatible with the selected Django and Python versions. Do not install optional integrations until their corresponding features are approved.

## 2.3 Frontend Dependencies

Suggested frontend packages:

```text
react
react-dom
typescript
react-router-dom
@tanstack/react-query
react-hook-form
zod
tailwindcss
recharts
vite
vite-plugin-pwa
```

Optional packages:

```text
date-fns
lucide-react
vitest
@testing-library/react
playwright
```

---

# 3. High-Level System Architecture

## 3.1 Architecture Style

HabitFlow will use a client-server architecture with a modular monolithic Django backend for the initial releases.

A modular monolith is recommended instead of microservices because the first version is expected to have a manageable scope. Modules can be separated into services later if scale or operational needs justify it.

## 3.2 Architecture Diagram

```text
                   USER DEVICES
             ------------------------
             |                      |
        Desktop Browser        Mobile Browser
             |                      |
             -----------+------------
                        |
                 React + TypeScript
                    PWA Frontend
                        |
                    HTTPS / JSON
                        |
                Django REST Framework
                        |
       -----------------------------------------
       |          |          |                 |
   Accounts    Habits      Timer            Goals
       |          |          |                 |
       -----------------------------------------
                        |
                 Shared Services
       -----------------------------------------
       |          |          |                 |
   Analytics  Notifications  Journal       Gamification
       |          |          |                 |
       -----------------------------------------
                        |
                   PostgreSQL
                        |
               ------------------
               |                |
             Redis          File Storage
               |
             Celery
               |
       Scheduled / Background Jobs
```

## 3.3 Component Responsibilities

### Frontend

- Render application pages and components.
- Validate user input before submission.
- Call backend APIs.
- Display habit and goal progress.
- Provide timer controls and local timer display.
- Cache the application shell for PWA use.
- Queue supported offline actions for later synchronization.

### Django Backend

- Authenticate users.
- Authorize access to user-owned resources.
- Validate and process API requests.
- Apply habit, goal, timer, and streak business rules.
- Calculate analytics.
- Persist data.
- Schedule background work.

### PostgreSQL

- Store user accounts and profiles.
- Store habits and schedules.
- Store completion records.
- Store timer sessions and goals.
- Store journal and notification records.
- Enforce relationships and data constraints.

### Redis and Celery

- Execute scheduled reminders.
- Process asynchronous email or push notifications.
- Generate reports when needed.
- Run periodic maintenance tasks.
- Avoid running long operations inside ordinary API requests.

---

# 4. Backend Architecture

## 4.1 Django Project Structure

Recommended structure:

```text
habitflow/
|
|-- backend/
|   |-- manage.py
|   |-- config/
|   |   |-- __init__.py
|   |   |-- settings/
|   |   |   |-- base.py
|   |   |   |-- development.py
|   |   |   |-- production.py
|   |   |-- urls.py
|   |   |-- asgi.py
|   |   |-- wsgi.py
|   |
|   |-- apps/
|   |   |-- accounts/
|   |   |-- habits/
|   |   |-- dashboard/
|   |   |-- timer/
|   |   |-- goals/
|   |   |-- analytics/
|   |   |-- journal/
|   |   |-- notifications/
|   |   |-- gamification/
|   |   |-- challenges/
|   |   |-- ai_coach/
|   |
|   |-- common/
|   |   |-- permissions.py
|   |   |-- pagination.py
|   |   |-- exceptions.py
|   |   |-- validators.py
|   |
|   |-- requirements/
|   |   |-- base.txt
|   |   |-- development.txt
|   |   |-- production.txt
|   |
|   |-- tests/
|   |-- .env.example
|
|-- frontend/
|   |-- public/
|   |-- src/
|   |   |-- api/
|   |   |-- assets/
|   |   |-- components/
|   |   |-- features/
|   |   |-- hooks/
|   |   |-- layouts/
|   |   |-- pages/
|   |   |-- routes/
|   |   |-- types/
|   |   |-- utils/
|   |   |-- App.tsx
|   |   |-- main.tsx
|   |-- package.json
|
|-- infrastructure/
|   |-- docker/
|   |-- nginx/
|
|-- docs/
|   |-- PRD.md
|   |-- TRD.md
|
|-- tests/
|-- docker-compose.yml
|-- .gitignore
|-- README.md
```

## 4.2 Django App Responsibilities

| Django App | Responsibility |
|---|---|
| accounts | User model, profile, authentication |
| habits | Habit definitions, schedules, daily logs |
| dashboard | Aggregated daily overview |
| timer | Timer sessions, presets, elapsed-time rules |
| goals | Goals, milestones, habit associations |
| analytics | Daily, weekly, monthly statistics |
| journal | Journal entries and mood records |
| notifications | Preferences, notifications, delivery |
| gamification | XP, levels, achievements and streak rewards |
| challenges | Challenge definitions and participation |
| ai_coach | Optional AI recommendations |

## 4.3 Backend Coding Conventions

- Use Django models for persistent entities.
- Use serializers for API input and output validation.
- Use viewsets or API views for request handling.
- Use service modules for complex business logic.
- Use custom permissions for resource ownership.
- Keep business logic out of serializers and views where practical.
- Use database transactions for multi-step operations.
- Use timezone-aware datetimes.
- Add type hints to service functions where practical.
- Keep secrets outside source control.

Suggested app-level organization:

```text
habits/
|-- migrations/
|-- models.py
|-- serializers.py
|-- views.py
|-- urls.py
|-- permissions.py
|-- services.py
|-- selectors.py
|-- tests/
```

---

# 5. Frontend Technical Requirements

## 5.1 Frontend Architecture

Use feature-based organization so each product module has its own components, API calls, types, and hooks.

Example:

```text
src/
|-- features/
|   |-- auth/
|   |-- habits/
|   |-- dashboard/
|   |-- timer/
|   |-- goals/
|   |-- analytics/
|   |-- journal/
|   |-- notifications/
|   |-- gamification/
|
|-- components/
|-- layouts/
|-- pages/
|-- api/
|-- hooks/
|-- routes/
|-- types/
|-- utils/
```

## 5.2 Frontend Responsibilities

- Display responsive pages.
- Manage form state.
- Validate form input.
- Communicate with REST APIs.
- Handle loading and error states.
- Display charts and reports.
- Maintain timer display state.
- Support theme preferences.
- Provide installable PWA behavior.

## 5.3 UI Pages

| Page | Route | Description |
|---|---|---|
| Landing | `/` | Product introduction |
| Register | `/register` | Account creation |
| Login | `/login` | User authentication |
| Dashboard | `/dashboard` | Daily overview |
| Habits | `/habits` | Habit list and management |
| Habit Details | `/habits/:id` | Habit history and settings |
| Calendar | `/calendar` | Calendar and history |
| Focus Center | `/focus` | Timer tools |
| Goals | `/goals` | Goal management |
| Analytics | `/analytics` | Productivity reports |
| Journal | `/journal` | Daily journal |
| Challenges | `/challenges` | Challenges and achievements |
| AI Coach | `/ai-coach` | Optional AI assistant |
| Profile | `/profile` | User profile |
| Settings | `/settings` | Preferences and privacy |

## 5.4 Frontend State Management

- Use React component state for local UI state.
- Use TanStack Query for server data fetching, caching, and invalidation.
- Use form libraries and schema validation for complex forms.
- Do not treat browser storage as the authoritative database.
- Clear sensitive cached data when a user logs out.

---

# 6. Database Design

## 6.1 Database Engine

PostgreSQL is the recommended database.

Reasons:

- Relational data integrity.
- Foreign key constraints.
- Transaction support.
- Indexing.
- JSON fields for limited flexible metadata.
- Strong compatibility with Django ORM.

## 6.2 Common Database Conventions

- Use UUID primary keys for major user-owned entities.
- Use `created_at` and `updated_at` timestamps where appropriate.
- Store timestamps in UTC.
- Store the user's IANA time zone, such as `Asia/Kolkata`, in the profile.
- Use foreign keys with deliberate deletion behavior.
- Add indexes for frequently filtered columns.
- Use database constraints for uniqueness and valid ranges.
- Avoid storing calculated values that can be derived unless caching or reporting needs justify it.

## 6.3 Proposed Tables

### A. users

Django's custom user model should be created at the beginning of the project.

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| email | Email | Unique |
| password | Django password field | Hashed |
| first_name | String | Optional |
| last_name | String | Optional |
| is_active | Boolean | Default true |
| is_staff | Boolean | Default false |
| date_joined | DateTime | Required |

### B. user_profiles

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| user_id | UUID | One-to-one FK |
| avatar | File URL/path | Nullable |
| timezone | String | Default `UTC` |
| theme | String | `light`, `dark`, `system` |
| preferred_language | String | Optional |
| created_at | DateTime | Required |
| updated_at | DateTime | Required |

### C. habit_categories

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| user_id | UUID | Nullable FK for system categories |
| name | String | Required |
| color | String | Optional |
| icon | String | Optional |
| is_system | Boolean | Default false |

### D. habits

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| user_id | UUID | FK to users |
| category_id | UUID | Nullable FK |
| name | String | Required |
| description | Text | Optional |
| tracking_type | String | Boolean, numeric, duration |
| target_value | Decimal | Nullable |
| unit | String | Nullable |
| priority | String | Low, medium, high |
| start_date | Date | Required |
| end_date | Date | Nullable |
| status | String | Active, paused, archived |
| created_at | DateTime | Required |
| updated_at | DateTime | Required |

### E. habit_schedules

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| habit_id | UUID | FK to habits |
| frequency_type | String | Daily, weekly, custom |
| weekdays | JSON/Array | Scheduled weekdays |
| weekly_target | Integer | Nullable |
| reminder_time | Time | Nullable |
| effective_from | Date | Required |
| effective_until | Date | Nullable |

### F. habit_logs

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| habit_id | UUID | FK to habits |
| user_id | UUID | FK to users |
| log_date | Date | Required |
| status | String | Completed, partial, missed |
| actual_value | Decimal | Nullable |
| note | Text | Nullable |
| created_at | DateTime | Required |
| updated_at | DateTime | Required |

Add a uniqueness constraint on `(habit_id, log_date)` unless the product later supports multiple entries per habit per day. If multiple entries are required, introduce a separate event table and define how daily totals are aggregated.

### G. goals

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| user_id | UUID | FK to users |
| name | String | Required |
| description | Text | Nullable |
| category | String | Nullable |
| start_date | Date | Required |
| deadline | Date | Nullable |
| target_value | Decimal | Nullable |
| current_value | Decimal | Default zero |
| status | String | Active, completed, paused, cancelled |
| created_at | DateTime | Required |
| updated_at | DateTime | Required |

### H. goal_milestones

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| goal_id | UUID | FK to goals |
| title | String | Required |
| target_date | Date | Nullable |
| completed_at | DateTime | Nullable |
| status | String | Pending, completed |

### I. goal_habits

Join table connecting goals and habits.

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| goal_id | UUID | FK to goals |
| habit_id | UUID | FK to habits |
| created_at | DateTime | Required |

Add a unique constraint on `(goal_id, habit_id)`.

### J. timer_sessions

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| user_id | UUID | FK to users |
| habit_id | UUID | Nullable FK |
| goal_id | UUID | Nullable FK |
| timer_type | String | Pomodoro, stopwatch, countdown |
| status | String | Running, paused, completed, cancelled |
| started_at | DateTime | Nullable |
| ended_at | DateTime | Nullable |
| accumulated_seconds | Integer | Default zero |
| current_segment_started_at | DateTime | Nullable |
| planned_duration_seconds | Integer | Nullable |
| notes | Text | Nullable |
| created_at | DateTime | Required |
| updated_at | DateTime | Required |

### K. timer_presets

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| user_id | UUID | FK to users |
| name | String | Required |
| timer_type | String | Required |
| focus_seconds | Integer | Nullable |
| short_break_seconds | Integer | Nullable |
| long_break_seconds | Integer | Nullable |
| countdown_seconds | Integer | Nullable |

### L. journal_entries

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| user_id | UUID | FK to users |
| entry_date | Date | Required |
| title | String | Nullable |
| content | Text | Required |
| created_at | DateTime | Required |
| updated_at | DateTime | Required |

### M. mood_logs

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| user_id | UUID | FK to users |
| mood | String | Required |
| note | Text | Nullable |
| recorded_at | DateTime | Required |

### N. notifications

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| user_id | UUID | FK to users |
| title | String | Required |
| message | Text | Required |
| notification_type | String | Required |
| scheduled_at | DateTime | Nullable |
| sent_at | DateTime | Nullable |
| read_at | DateTime | Nullable |
| status | String | Pending, sent, failed, read |

### O. achievements and user_achievements

`achievements` stores system-defined achievement rules. `user_achievements` stores each user's unlocked achievements.

Important fields include:

- Achievement ID.
- Name.
- Description.
- Rule type.
- Rule threshold.
- XP reward.
- User ID.
- Unlocked timestamp.

### P. challenges and challenge_participants

These tables support optional individual and group challenges.

Important fields include:

- Challenge name.
- Description.
- Start and end dates.
- Challenge target.
- Created by.
- Participant user.
- Progress.
- Participation status.

### Q. ai_recommendations

Optional table for AI-generated suggestions.

Important fields include:

- User ID.
- Recommendation type.
- Recommendation text.
- Generated timestamp.
- Model/provider metadata where appropriate.
- User feedback.
- Status.

Avoid storing unnecessary personal data or raw AI prompts containing sensitive information.

## 6.4 Key Relationships

```text
User
 |
 |---- UserProfile
 |
 |---- Habits
 |       |
 |       |---- HabitSchedules
 |       |
 |       |---- HabitLogs
 |
 |---- Goals
 |       |
 |       |---- GoalMilestones
 |       |
 |       |---- GoalHabits ---- Habits
 |
 |---- TimerSessions
 |
 |---- TimerPresets
 |
 |---- JournalEntries
 |
 |---- MoodLogs
 |
 |---- Notifications
 |
 |---- UserAchievements
 |
 |---- ChallengeParticipants
 |
 |---- AIRecommendations
```

## 6.5 Database Indexing

Recommended indexes:

- `habits(user_id, status)`
- `habit_logs(user_id, log_date)`
- `habit_logs(habit_id, log_date)`
- `goals(user_id, status)`
- `timer_sessions(user_id, created_at)`
- `journal_entries(user_id, entry_date)`
- `notifications(user_id, status, scheduled_at)`

Review query plans before adding additional indexes. Indexes should support actual query patterns and should not be added indiscriminately.

---

# 7. API Design

## 7.1 API Standards

- API style: REST.
- Data format: JSON.
- Base path: `/api/v1/`.
- Transport: HTTPS.
- Authentication: Secure session authentication or token-based authentication.
- Date/time format: ISO 8601.
- Pagination: Page-number or cursor-based where appropriate.
- Error responses: Consistent JSON structure.
- API documentation: OpenAPI.

## 7.2 Standard Success Response

Example:

```json
{
  "success": true,
  "message": "Habit created successfully.",
  "data": {
    "id": "uuid",
    "name": "Read 10 pages"
  }
}
```

## 7.3 Standard Error Response

Example:

```json
{
  "success": false,
  "message": "Validation failed.",
  "errors": {
    "name": ["This field is required."]
  }
}
```

## 7.4 Authentication Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/auth/register/` | Register user |
| POST | `/api/v1/auth/login/` | Authenticate user |
| POST | `/api/v1/auth/logout/` | End session |
| POST | `/api/v1/auth/token/refresh/` | Refresh token if JWT is used |
| POST | `/api/v1/auth/password-reset/` | Request password reset |
| GET | `/api/v1/auth/profile/` | Get profile |
| PATCH | `/api/v1/auth/profile/` | Update profile |

## 7.5 Habit Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/habits/` | List user's habits |
| POST | `/api/v1/habits/` | Create habit |
| GET | `/api/v1/habits/{id}/` | Retrieve habit |
| PATCH | `/api/v1/habits/{id}/` | Update habit |
| DELETE | `/api/v1/habits/{id}/` | Delete or archive habit |
| POST | `/api/v1/habits/{id}/logs/` | Record daily progress |
| GET | `/api/v1/habits/{id}/logs/` | Retrieve habit history |
| GET | `/api/v1/habits/today/` | Get today's scheduled habits |

## 7.6 Timer Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/timer/sessions/` | List timer sessions |
| POST | `/api/v1/timer/sessions/` | Create a timer session |
| GET | `/api/v1/timer/sessions/{id}/` | Retrieve session |
| POST | `/api/v1/timer/sessions/{id}/pause/` | Pause session |
| POST | `/api/v1/timer/sessions/{id}/resume/` | Resume session |
| POST | `/api/v1/timer/sessions/{id}/complete/` | Complete session |
| POST | `/api/v1/timer/sessions/{id}/cancel/` | Cancel session |
| GET | `/api/v1/timer/presets/` | List presets |
| POST | `/api/v1/timer/presets/` | Create preset |

## 7.7 Goal Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/goals/` | List goals |
| POST | `/api/v1/goals/` | Create goal |
| GET | `/api/v1/goals/{id}/` | Retrieve goal |
| PATCH | `/api/v1/goals/{id}/` | Update goal |
| DELETE | `/api/v1/goals/{id}/` | Delete goal |
| POST | `/api/v1/goals/{id}/milestones/` | Add milestone |

## 7.8 Analytics Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/analytics/daily/` | Daily statistics |
| GET | `/api/v1/analytics/weekly/` | Weekly statistics |
| GET | `/api/v1/analytics/monthly/` | Monthly statistics |
| GET | `/api/v1/analytics/habits/` | Habit performance |
| GET | `/api/v1/analytics/focus-time/` | Focus time statistics |

## 7.9 Journal Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/journal/` | List entries |
| POST | `/api/v1/journal/` | Create entry |
| GET | `/api/v1/journal/{id}/` | Retrieve entry |
| PATCH | `/api/v1/journal/{id}/` | Update entry |
| DELETE | `/api/v1/journal/{id}/` | Delete entry |

## 7.10 Notifications Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/notifications/` | List notifications |
| POST | `/api/v1/notifications/{id}/read/` | Mark as read |
| GET | `/api/v1/notification-preferences/` | Get preferences |
| PATCH | `/api/v1/notification-preferences/` | Update preferences |

## 7.11 API Security and Ownership

Every endpoint that accesses user-owned data must:

1. Require authentication unless explicitly public.
2. Filter database queries by the authenticated user.
3. Validate ownership of referenced objects.
4. Reject attempts to access another user's records.
5. Validate all request data on the server.
6. Apply rate limits to sensitive endpoints.

Never trust a `user_id` supplied by the client to determine ownership. Derive the owner from the authenticated request.

---

# 8. Core Business Logic

## 8.1 Habit Scheduling

The backend must determine whether a habit is scheduled for a given local date.

Supported schedule types:

- Daily.
- Selected weekdays.
- Weekly target.
- Custom schedule.

Scheduling logic must consider:

- Habit start date.
- Optional end date.
- Active, paused, or archived status.
- User's time zone.
- Effective schedule dates.

## 8.2 Habit Completion

When a user records progress:

1. Authenticate the user.
2. Retrieve the habit using both habit ID and user ownership.
3. Validate that the habit is active and applicable to the selected date.
4. Validate the tracking value.
5. Create or update the daily log.
6. Recalculate relevant progress.
7. Record any eligible achievement event.
8. Return the updated habit state.

Use a database transaction for operations that must succeed or fail together.

## 8.3 Streak Calculation

A streak is the number of consecutive scheduled occurrences completed according to the habit schedule.

Rules:

- Non-scheduled days do not break a streak.
- A missed scheduled occurrence breaks the current streak.
- Future scheduled dates do not count as missed.
- Paused periods should follow a clearly defined product rule.
- Weekly-target habits require a separate weekly completion rule.
- Historical edits should trigger recalculation for the affected period.

Do not use a simple calendar-day difference for all habit frequencies.

## 8.4 Progress Calculation

For numeric habits:

`Progress Percentage = (Actual Value / Target Value) × 100`

For display, progress may be capped at 100%, while the actual value should remain available for users who exceed their target.

For duration habits, store durations in seconds or another consistent base unit and convert for display.

## 8.5 Goal Progress

Goal progress should be calculated using the goal's defined measurement method.

Possible methods:

- Numeric target.
- Completed milestones.
- Linked habit consistency.
- Manually updated progress.

The method must be selected when the goal is created. Do not combine different progress methods without an explicit rule.

---

# 9. Timer Engine – Technical Specification

## 9.1 Timer Modes

### Pomodoro

Default configuration:

- Focus: 25 minutes.
- Short break: 5 minutes.
- Long break: 15 minutes.
- Long break after a configurable number of focus sessions.

All durations must be configurable by the user.

### Stopwatch

- Starts counting from zero.
- Supports pause and resume.
- Supports lap recording.
- Can be associated with a habit or goal.
- Saves elapsed active time when the user finishes the session.

### Countdown

- User specifies hours, minutes, and seconds.
- Timer counts down to zero.
- Completion triggers an alert.
- Timer may be saved as a preset.

## 9.2 Timer State Machine

```text
       CREATED
          |
        START
          |
       RUNNING
       /     \
    PAUSE   COMPLETE
      |        |
    PAUSED  COMPLETED
      |
    RESUME
      |
    RUNNING

RUNNING or PAUSED
       |
     CANCEL
       |
    CANCELLED
```

Invalid transitions must be rejected by the backend.

## 9.3 Accurate Time Calculation

Do not rely on a browser's `setInterval()` as the source of truth.

For a running segment:

`Elapsed Seconds = Current UTC Timestamp - Segment Start Timestamp`

For paused and resumed sessions:

`Total Active Seconds = Accumulated Seconds + Current Running Segment Seconds`

When pausing:

1. Validate that the session is running.
2. Calculate elapsed seconds for the active segment.
3. Add the segment duration to accumulated seconds.
4. Clear the active segment start timestamp.
5. Change status to paused.

When resuming:

1. Validate that the session is paused.
2. Set a new active segment start timestamp.
3. Change status to running.

When completing:

1. Validate the current state.
2. Calculate any remaining active segment.
3. Save total active duration.
4. Set the end timestamp.
5. Mark the session completed.
6. Prevent duplicate completion processing.

Use timezone-aware timestamps. For elapsed duration calculations, use a consistent server-side time source and consider clock skew between clients and servers.

## 9.4 Timer API Example

Create a session:

```http
POST /api/v1/timer/sessions/
Content-Type: application/json
```

Request:

```json
{
  "timer_type": "pomodoro",
  "habit_id": "habit-uuid",
  "planned_duration_seconds": 1500
}
```

Response:

```json
{
  "success": true,
  "data": {
    "id": "session-uuid",
    "status": "running",
    "started_at": "2026-12-11T10:00:00Z",
    "planned_duration_seconds": 1500
  }
}
```

Pause a session:

```http
POST /api/v1/timer/sessions/session-uuid/pause/
```

Complete a session:

```http
POST /api/v1/timer/sessions/session-uuid/complete/
```

These are illustrative contracts. The implementation must define exact serializers, validation errors, and concurrency behavior.

## 9.5 Timer Reliability Requirements

- A browser refresh must not reset a server-recorded running session.
- A minimized browser must not cause elapsed time to stop.
- Paused time must not count as focus time.
- Repeated pause or completion requests must be handled idempotently.
- A user should not have conflicting active sessions unless multi-session support is explicitly introduced.
- A session must be owned by the authenticated user.
- The frontend should periodically reconcile its display with the backend.
- The application should define how abandoned running sessions are recovered.

---

# 10. Notifications and Background Processing

## 10.1 Celery Tasks

Use Celery for work that should not block an API response.

Examples:

- Habit reminders.
- Goal deadline reminders.
- Daily summaries.
- Weekly reports.
- Email delivery.
- Push notification delivery.
- Periodic cleanup.

## 10.2 Scheduled Jobs

| Job | Frequency |
|---|---|
| Habit reminder dispatch | Based on user reminder settings |
| Goal deadline check | Daily |
| Daily summary | User-configured time |
| Weekly report | User-configured day and time |
| Expired token or data cleanup | Scheduled |
| Notification retry | Based on retry policy |

All scheduled jobs must respect each user's time zone.

## 10.3 Notification Delivery

The notification service should:

1. Find eligible pending notifications.
2. Check user preferences.
3. Send through the configured channel.
4. Record delivery status.
5. Retry transient failures.
6. Avoid duplicate delivery where possible.

Browser push requires user permission and a valid push subscription. Push delivery is not guaranteed by the browser or operating system.

---

# 11. PWA and Offline Synchronization

## 11.1 PWA Requirements

- Provide a valid web app manifest.
- Register a service worker.
- Cache static application assets.
- Provide install instructions where supported.
- Use responsive layouts.
- Provide an offline fallback page.
- Support secure origins (HTTPS in production).

## 11.2 Offline Capabilities

The first version may support:

- Viewing previously cached application shell.
- Viewing selected cached data.
- Queueing supported habit updates.
- Synchronizing queued updates after connectivity returns.

Authentication, sensitive account operations, AI requests, and other server-dependent functions may require connectivity.

## 11.3 Synchronization Strategy

- Server database remains the source of truth.
- Each offline mutation should have a unique client-generated operation ID.
- The server should process repeated operation IDs idempotently.
- Store the local creation timestamp and server processing timestamp where useful.
- Define conflict behavior for edits to the same record.
- Display synchronization status to the user.
- Do not silently overwrite newer server data.

For the MVP, use a simple last-write-wins policy only for fields where that behavior is acceptable. Use explicit conflict handling for records where data loss would be harmful.

---

# 12. Authentication and Authorization

## 12.1 Authentication Options

Choose one primary authentication approach for the first release:

**Option A: Django Session Authentication**

Suitable when frontend and backend are served under the same site or a carefully configured trusted origin.

Requirements:
- Secure, HttpOnly session cookie.
- CSRF protection.
- Secure cookie settings in production.
- Session expiration policy.

**Option B: Token Authentication**

Suitable for separately hosted clients and API consumers.

Requirements:
- Short-lived access tokens.
- Secure refresh-token handling.
- Token rotation and revocation where supported.
- Avoid storing long-lived tokens in insecure browser storage.

Do not enable multiple authentication schemes without a clear need and security review.

## 12.2 Authorization

- All private API endpoints require authentication.
- Users can access only their own habits, goals, timer sessions, journals, and analytics.
- Object-level permissions must be checked on detail and mutation endpoints.
- Admin access must be restricted to authorized staff.
- Public challenge information, if introduced, must follow explicit visibility settings.

---

# 13. Security Requirements

## 13.1 Application Security

- Enforce HTTPS in production.
- Use Django's password hashing.
- Keep `DEBUG=False` in production.
- Configure allowed hosts.
- Configure trusted origins and CORS narrowly.
- Enable secure cookies.
- Apply CSRF protection where cookie authentication is used.
- Validate and sanitize user input.
- Use Django ORM or parameterized queries.
- Apply rate limiting to login and sensitive endpoints.
- Limit upload file size and validate file types.
- Store secrets in environment variables or a secrets manager.
- Avoid logging passwords, tokens, journal contents, or sensitive personal data.

## 13.2 Data Isolation

Every user-owned query must be scoped to the authenticated user.

Example:

```python
def get_queryset(self):
    return Habit.objects.filter(user=self.request.user)
```

Do not retrieve an object by ID alone and assume the user owns it.

## 13.3 File Upload Security

For profile images and other uploads:

- Validate file extension and actual file type.
- Limit file size.
- Generate safe storage names.
- Store uploads outside executable application paths.
- Use private storage for private user content.
- Do not trust client-provided MIME types alone.

## 13.4 Privacy

- Collect only data required by product features.
- Provide account deletion and data export processes.
- Restrict journal and mood records to their owner.
- Obtain permission before sharing data with AI providers or accountability partners.
- Document retention and deletion rules.
- Do not expose private records in analytics or logs.

---

# 14. Analytics Implementation

## 14.1 Metrics

The analytics service should calculate:

- Scheduled habits.
- Completed habits.
- Partial habit progress.
- Completion percentage.
- Current streak.
- Longest streak.
- Total active focus time.
- Focus sessions completed.
- Goal progress.
- Category-wise performance.

## 14.2 Date and Time Handling

- Store event timestamps in UTC.
- Convert to the user's configured time zone for daily and weekly grouping.
- Use local calendar dates for habit logs.
- Define the start of the week consistently.
- Handle daylight-saving changes for users in applicable time zones.

## 14.3 Performance

- Use database aggregation for suitable calculations.
- Avoid loading all historical records into application memory.
- Add indexes for date-based queries.
- Cache expensive summaries only when necessary.
- Invalidate cached analytics after relevant data changes.

---

# 15. AI Coach Integration (Optional)

## 15.1 Architecture

The AI feature must be accessed through the Django backend.

```text
React Frontend
      |
      | User request
      |
Django AI Coach API
      |
      | Minimized, permitted context
      |
AI Provider API
      |
      | Recommendation
      |
Django Validation
      |
React Frontend
```

## 15.2 Requirements

- Store provider credentials only on the server.
- Ask for user consent before sharing relevant personal activity data.
- Minimize the data sent to the provider.
- Apply request limits and usage controls.
- Handle provider timeouts and failures.
- Validate and safely display generated content.
- Do not let AI directly modify habits or goals without user confirmation.
- Keep core habit tracking functional if the AI service is unavailable.

## 15.3 Fallback

If the AI provider is unavailable, display a clear error and allow users to continue using all non-AI features.

---

# 16. Error Handling and Logging

## 16.1 Error Handling

The backend should return consistent error responses for:

- Validation errors.
- Authentication failures.
- Permission failures.
- Missing resources.
- Conflicting updates.
- Rate-limit violations.
- Unexpected server errors.

Do not expose stack traces or internal database details to users in production.

## 16.2 Logging

Log:

- Application errors.
- Failed background tasks.
- Authentication security events.
- API request metadata where appropriate.
- Timer state transition failures.
- Synchronization conflicts.

Do not log:

- Plain-text passwords.
- Access or refresh tokens.
- Secret keys.
- Full private journal entries.
- Sensitive personal content.

Use structured logs with request IDs or correlation IDs where practical.

---

# 17. Testing Strategy

## 17.1 Backend Unit Tests

Test:

- Habit schedule calculations.
- Habit completion rules.
- Streak calculations.
- Numeric and duration progress.
- Timer state transitions.
- Timer elapsed-time calculations.
- Goal progress.
- Analytics calculations.
- Notification scheduling.

## 17.2 API Tests

Test:

- Registration and login.
- Authentication-required endpoints.
- User ownership restrictions.
- Request validation.
- Correct status codes.
- Pagination and filtering.
- Duplicate requests.
- Invalid state transitions.

## 17.3 Frontend Tests

Test:

- Form validation.
- Navigation.
- Habit creation and completion.
- Timer controls.
- Loading and error states.
- Responsive layouts.
- Theme settings.

## 17.4 End-to-End Tests

Important user journeys:

1. Register and log in.
2. Create a habit.
3. Complete a habit.
4. Start and complete a timer session.
5. Verify updated focus statistics.
6. Create a goal and milestone.
7. Open the same account on another device.
8. Verify synchronized data.
9. Test offline queue and reconnection.
10. Delete a user account and verify applicable data deletion.

## 17.5 Security Tests

- Attempt to access another user's records.
- Test unauthorized API requests.
- Test invalid and expired credentials.
- Test CSRF protections where applicable.
- Test file upload validation.
- Test rate limiting.
- Check for exposed secrets.
- Run dependency vulnerability checks.

---

# 18. Deployment and DevOps

## 18.1 Environments

Maintain separate environments:

- Local development.
- Testing / staging.
- Production.

Each environment should have separate credentials and configuration.

## 18.2 Environment Variables

Example `.env.example`:

```env
DJANGO_SECRET_KEY=replace-me
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=localhost,example.com

DATABASE_URL=postgresql://user:password@localhost:5432/habitflow

REDIS_URL=redis://localhost:6379/0

FRONTEND_URL=http://localhost:5173

EMAIL_HOST=
EMAIL_PORT=
EMAIL_HOST_USER=
EMAIL_HOST_PASSWORD=

AI_PROVIDER_API_KEY=
```

The example file must contain placeholders only. Never commit real secrets.

## 18.3 Docker Services

A development Docker Compose setup may include:

- Django API.
- React frontend.
- PostgreSQL.
- Redis.
- Celery worker.
- Celery beat scheduler.

Production deployment should use managed services or appropriately secured containers, persistent storage, health checks, and backup policies.

## 18.4 Deployment Checklist

- Set production environment variables.
- Disable Django debug mode.
- Configure HTTPS.
- Configure allowed hosts.
- Configure trusted origins and CORS.
- Run database migrations.
- Collect static files.
- Configure persistent media storage.
- Start application workers.
- Start background workers and scheduler.
- Configure backups.
- Configure monitoring and alerting.
- Verify health endpoints.
- Test authentication and core workflows.

---

# 19. Performance and Scalability

## 19.1 Performance Requirements

- Paginate long lists and historical records.
- Optimize database queries.
- Avoid N+1 query patterns.
- Use `select_related` and `prefetch_related` where appropriate.
- Cache only data that can be safely cached.
- Compress and optimize static assets.
- Load charts and heavy components when needed.
- Keep background processing out of synchronous API requests.

## 19.2 Scalability Approach

Initial architecture:

- One modular Django backend.
- One PostgreSQL database.
- Redis for cache and task broker.
- Celery workers for background tasks.
- React PWA frontend.

Potential future improvements:

- Separate background worker pools.
- Read replicas for reporting workloads.
- Dedicated analytics processing.
- Object storage for uploaded media.
- Separate services only when operational evidence justifies them.

---

# 20. Implementation Roadmap

## Phase 1: Project Foundation

Tasks:

- Set up Git repository.
- Create Python virtual environment.
- Install Django and dependencies.
- Configure PostgreSQL.
- Create custom user model.
- Configure React and TypeScript.
- Configure frontend-backend communication.
- Set up environment configuration.
- Add automated test setup.

Deliverable: Running application skeleton with database connectivity and authentication foundation.

## Phase 2: Authentication and Profiles

Tasks:

- Registration.
- Login and logout.
- Password reset.
- User profile.
- Authorization and ownership permissions.
- Authentication tests.

Deliverable: Secure user account system.

## Phase 3: Habit Management

Tasks:

- Habit models.
- Categories.
- Schedules.
- Habit creation and editing.
- Daily completion records.
- Habit history.
- Streak calculations.

Deliverable: Functional habit tracking system.

## Phase 4: Dashboard and Calendar

Tasks:

- Daily overview API.
- Dashboard UI.
- Calendar UI.
- Historical habit views.
- Completion summaries.

Deliverable: Daily and historical progress dashboard.

## Phase 5: Timer Module

Tasks:

- Timer session model.
- Pomodoro mode.
- Stopwatch mode.
- Countdown mode.
- Pause and resume.
- Timestamp-based elapsed time.
- Habit association.
- Session history.
- Timer tests.

Deliverable: Reliable timer and focus tracking system.

## Phase 6: Goals and Analytics

Tasks:

- Goal management.
- Milestones.
- Habit-goal associations.
- Daily, weekly, monthly analytics.
- Charts and reports.
- CSV export.

Deliverable: Goal and performance management.

## Phase 7: Journal and Notifications

Tasks:

- Journal CRUD APIs.
- Mood tracking.
- Notification preferences.
- Celery and Redis setup.
- Scheduled reminders.
- Delivery and retry handling.

Deliverable: Personal journal and reminder system.

## Phase 8: PWA and Synchronization

Tasks:

- Web app manifest.
- Service worker.
- Installability.
- Offline application shell.
- Offline action queue.
- Idempotent synchronization.
- Cross-device testing.

Deliverable: Installable mobile and desktop web experience.

## Phase 9: Advanced Features

Tasks:

- XP and achievements.
- Challenges.
- Accountability features.
- Optional AI Coach.
- Advanced analytics.

Deliverable: Expanded productivity platform.

## Phase 10: Production Release

Tasks:

- Full regression testing.
- Security review.
- Performance testing.
- Production configuration.
- Database backup verification.
- Deployment.
- Monitoring and error reporting.

Deliverable: Production-ready HabitFlow release.

---

# 21. Acceptance Criteria

The MVP is considered technically complete when:

- Users can register, log in, and log out.
- Users can create, edit, archive, and manage habits.
- Habit schedules work correctly.
- Users can record daily habit progress.
- Streaks respect scheduled days.
- Dashboard displays correct daily information.
- Calendar displays historical activity.
- Pomodoro, stopwatch, and countdown modes work.
- Timer sessions survive page refreshes where applicable.
- Paused time is excluded from focus duration.
- Timer sessions can be linked to habits.
- Basic analytics display correct values.
- User data is isolated between accounts.
- The application works on supported mobile and desktop browsers.
- Data is synchronized through the backend.
- Automated tests cover critical business logic.
- Production secrets are not committed to source control.

---

# 22. Risks and Technical Mitigations

| Technical Risk | Mitigation |
|---|---|
| Browser timer throttling | Timestamp-based timer calculations |
| Duplicate API submissions | Idempotency keys and database constraints |
| Incorrect streaks | Schedule-aware calculation service |
| Time-zone errors | UTC storage and user-local date logic |
| Data leakage | User-scoped querysets and object permissions |
| Offline conflicts | Operation IDs and defined conflict policies |
| Notification failures | Retry policies and delivery status |
| Database performance | Query optimization and indexing |
| AI provider outage | Optional integration and fallback |
| Feature complexity | Modular architecture and phased delivery |

---

# 23. Technical Decisions and Open Questions

The following decisions should be confirmed before implementation:

| Decision | Recommended Initial Choice |
|---|---|
| Backend framework | Django + Django REST Framework |
| Frontend | React + TypeScript |
| Database | PostgreSQL |
| Application architecture | Modular monolith |
| Authentication | Django session authentication for same-site deployment, or carefully configured token authentication |
| Timer source of truth | Backend timestamps |
| Offline support | Limited MVP support, expanded later |
| AI Coach | Optional later release |
| Social features | Later release |
| File storage | Local development storage; managed object storage in production |
| Deployment | Docker-based deployment |

---

# 24. Final Technical Summary

HabitFlow will be implemented as a modular, Python-powered productivity platform.

The Django backend will manage authentication, habits, schedules, timer sessions, goals, analytics, journals, and notifications. PostgreSQL will store persistent data. Redis and Celery will support background processing. A React and TypeScript frontend will provide responsive desktop and mobile experiences through a Progressive Web App.

The initial release will prioritize secure authentication, habit management, a daily dashboard, calendar history, timer functionality, and basic analytics. Advanced features such as AI coaching, group challenges, and accountability tools will be added in later releases.

### Technical Vision

Build a secure, maintainable, and scalable productivity platform that allows users to track habits, manage time, measure consistency, and improve their daily routines from any supported device.

---

**End of Technical Requirements Document (TRD)**

| Document Detail | Value |
|---|---|
| Document Version | 1.0 |
| Project | HabitFlow |
| Primary Backend Language | Python |
| Backend Framework | Django |
| API Framework | Django REST Framework |
| Frontend | React + TypeScript |
| Database | PostgreSQL |
| Platform | Cross-Platform PWA |
