# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- Sign up for activities as an authenticated teacher
- View participant lists without signing in
- Teacher login with credentials stored as password hashes in a local JSON file

## Getting Started

1. Install the dependencies:

   ```
   pip install -r requirements.txt
   ```

2. Create or reset a teacher account. The password is prompted securely and is
   stored as a salted hash in `src/teachers.json`, which is ignored by Git:

   ```
   python src/manage_teachers.py teachername
   ```

3. Configure `SESSION_SECRET` with a long, random value in the server
   environment. Do not commit credentials or the session secret. If omitted,
   the app uses a random process-local key, so existing sessions expire when
   the server restarts.

4. Run the application from the repository root:

   ```
   uvicorn src.app:app --reload
   ```

5. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint                                                          | Description                                                        |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------------------------ |
| GET    | `/activities`                                                     | Public activity details and participant lists                      |
| GET    | `/auth/status`                                                    | Check whether the current browser has an authenticated teacher     |
| POST   | `/auth/login`                                                      | Log in with a teacher username and password                        |
| POST   | `/auth/logout`                                                     | Clear the teacher login cookie                                     |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Teacher-only student registration                                  |
| DELETE | `/activities/{activity_name}/unregister?email=student@mergington.edu` | Teacher-only removal of a student from an activity              |

## Data Model

The application uses a simple data model with meaningful identifiers:

1. **Activities** - Uses activity name as identifier:

   - Description
   - Schedule
   - Maximum number of participants allowed
   - List of student emails who are signed up

2. **Students** - Uses email as identifier:
   - Name
   - Grade level

All data is stored in memory, which means data will be reset when the server restarts.
