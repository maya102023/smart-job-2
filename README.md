## Smart Job Platform – Run & Test Guide

This guide explains how to **run the project locally** and **test the Job Seeker dashboard features** that are already implemented (CV upload & auto‑fill, job matches, notifications, application status, and profile updates).

### 1. Requirements

- **Python** 3.10+  
- **MySQL** server running locally  
- `pip` for installing Python packages

### 2. Install Python dependencies

From the project root (`smart-job-platform2`):

```bash
pip install -r requirements.txt
```

### 3. Configure the database

The app is currently configured (in `app/__init__.py`) to use:

```python
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:Mayamikh123##@localhost/smart_job_db'
```

Adjust this string to match your local MySQL credentials if needed:

```python
mysql+pymysql://<USER>:<PASSWORD>@localhost/<DATABASE_NAME>
```

Then, in MySQL:

```sql
CREATE DATABASE smart_job_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 4. Initialize the database schema

This project uses **Flask-Migrate**. From the project root:

```bash
set FLASK_APP=create_tables.py  # on Windows PowerShell: $env:FLASK_APP="create_tables.py"
flask db upgrade
```

This applies all existing migrations and creates the tables (users, job_seekers, jobs, applications, notifications, etc.).

> If you add new fields later (e.g. to `Notification`), create and apply a new migration with:
> ```bash
> flask db migrate -m "Describe changes"
> flask db upgrade
> ```

### 5. Run the development server

From the project root:

```bash
python run.py
```

By default the app runs on `http://127.0.0.1:5000/`.

### 6. Create test users

All authentication is handled through the unified **auth** controller (`/login`, `/logout`, `/signup`).  
Legacy URLs like `/jobseeker/login` simply redirect to the unified login page.

#### 6.1 Job Seeker

1. Open `http://127.0.0.1:5000/signup` (or `/auth/signup`) and choose **Job Seeker**, or go directly to `/jobseeker/signup`.  
2. Fill in the form and submit. This creates a `User` with role `job_seeker` and a linked `JobSeeker` profile.  
   - If you upload a CV during signup, the backend will parse it and auto‑create related rows in `job_seeker_skills`, `job_seeker_experience`, `job_seeker_education`, and `job_seeker_projects`.  
3. After successful signup, go to `/login`, select **Job Seeker**, and log in with the same email and password.

#### 6.2 Recruiter (Employer)

1. Go to `/employer/signup`.  
2. Create an employer account. This creates a `User` with role `recruiter` and a linked `Recruiter` profile.  
3. After successful signup, go to `/login`, select **Employer**, and log in with the same email and password.

> You can log out at any time via `/logout`.

### 7. Test the Job Seeker dashboard features

#### 7.1 Job Seeker dashboard access

1. Log in as the **Job Seeker** (`/login` with **Job Seeker** selected).  
2. Visit `/jobseeker/dashboard` (you will also be redirected here automatically after login).  
3. You should see:
   - Application stats (total, pending, accepted).  
   - A table of applications (if any exist).  
   - A **Find Job Matches** button.  
   - A **Notifications** panel.  
   - A **Profile Snapshot** card.

#### 7.2 Profile & CV upload / auto‑fill

1. From the dashboard, click **Edit Profile** (links to `/jobseeker/profile`).  
2. On the profile page:
   - Update basic fields (name, phone, location, preferences, notifications).  
   - Scroll to **“CV Upload & Auto-fill”**.
3. Choose a CV file (for best results, a `.txt` CV with clear sections like “Skills”, “Experience”, “Education”, “Projects”) and submit.
4. After upload:
   - The backend parses the CV using a lightweight parser (`app/services/cv_parser.py`).  
   - Existing structured records in the related tables (`job_seeker_skills`, `job_seeker_experience`, `job_seeker_education`, `job_seeker_projects`) are cleared and re‑created from the CV.  
   - The sections below the upload card show the parsed items.

#### 7.3 Job matches & notifications

1. Ensure there are some **active jobs** in the database (`jobs` table) with `required_skills` populated (comma‑separated strings).  
2. Ensure the Job Seeker has skills populated (from signup or CV upload).  
3. On `/jobseeker/dashboard`, click **Find Job Matches**:
   - This calls the AI‑like matcher (`app/services/ai_matching.py`), which:
     - Scores jobs based on skill overlap.  
     - Creates `Notification` records for the best matches.  
     - Logs `AIAction` rows for observability.
4. Check the **Notifications** panel:
   - You should see `new_job_match` messages.  
   - For each such notification, use the **Yes** / **No** buttons.  
   - Your response is saved on the notification (`job_seeker_response`) and shown as text afterward.

#### 7.4 Application status updates (Recruiter → Job Seeker)

To see the Accept/Reject flow end‑to‑end:

1. Ensure there is at least one **Application** row linking the Job Seeker to a Job.  
2. Log in as a **Recruiter** via `/login` (select **Employer**) using the account linked to that job.  
3. Call the recruiter route to update application status:
   - Route: `POST /employer/applications/<application_id>/status`  
   - Body: `status=accepted` or `status=rejected`  
   - Any other value is rejected (no “pending” allowed).
4. This route:
   - Updates the `Application.status`.  
   - Creates a `Notification` of type `application_status` for the Job Seeker.
5. Log back in as the Job Seeker and visit `/jobseeker/dashboard`:
   - The **Applications** table should show the updated status (Accepted or Rejected).  
   - The **Notifications** panel should include an application status message.

#### 7.5 Recruiter dashboard access

1. Log in as the **Employer** (`/login` with **Employer** selected).  
2. Visit `/employer/dashboard` (redirect target after login).  
3. The current implementation provides a basic recruiter dashboard shell that you can extend to list jobs and applications.

### 8. Where the main pieces live

- **App factory & DB setup**: `app/__init__.py`  
- **Entry point**: `run.py`  
- **Models**:
  - Job seeker & related: `app/models/job_seeker.py`, `JobSeekerSkills.py`, `JobSeekerExperience.py`, `JobSeekerEducation.py`, `JobSeekerProjects.py`  
  - Jobs & applications: `app/models/job.py`, `application.py`  
  - Notifications & AI actions: `app/models/notification.py`, `ai_action.py`
- **Controllers (routes)**:
  - Auth (login, logout, signup choice): `app/controllers/auth_controller.py`  
  - Job seeker (signup, dashboard, profile, matches, CV upload): `app/controllers/jobseeker_controller.py`  
  - Employer / recruiter (signup, dashboard, application status updates): `app/controllers/employer_controller.py`
- **Services (future‑ready AI & parsing)**:
  - CV parsing: `app/services/cv_parser.py`  
  - AI matching: `app/services/ai_matching.py`
- **Templates**:
  - Layout & shared: `app/templates/base.html`, `includes/header.html`, `includes/footer.html`  
  - Auth: `app/templates/accounts/*`  
  - Dashboards: `app/templates/dashboard/dashboard_jobseeker.html`, `dashboard_recruiter.html`, `dashboard/jobseeker_profile.html`

This should be enough context for another ChatGPT / AI agent (or any developer) to **run the project and manually test the current Job Seeker dashboard features** without needing to understand every internal detail.

