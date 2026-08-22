# NEXORA | Student Placement Intelligence Portal

A final-year CSE project with a futuristic UI and a simple, explainable Flask backend.

## Included

- Student registration and login
- SQLite for local development
- PostgreSQL support for deployment
- Resume upload and ATS-style scoring
- PDF, DOCX and TXT text extraction
- Resume analysis history
- Skill-based job matching
- Save/unsave jobs
- Skill-gap roadmap
- Mock interview practice
- Coding practice screen
- Profile management
- Responsive futuristic interface
- Vercel serverless deployment setup

## Local run

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000`.

Demo account:
- Email: `demo@nexora.local`
- Password: `demo123`

## Deploy to Vercel

Vercel supports Flask through its Python runtime and WSGI interface. This project includes `api/index.py` and `vercel.json` for that deployment model.

1. Create a GitHub repository and push this project.
2. Import the repository into Vercel.
3. Keep the project root as the repository root.
4. Add these environment variables in Vercel:
   - `SECRET_KEY`: a long random value
   - `DATABASE_URL`: your PostgreSQL connection string
5. Deploy.

The local SQLite database is intended for development. For a deployed application, use PostgreSQL because serverless local storage is not persistent. Resume files are processed from temporary storage on Vercel, while the analysis result is saved in PostgreSQL.

### Optional CLI deployment

```powershell
npm install -g vercel
vercel login
vercel --prod
```

## Project structure

```text
nexora_full/
├── api/
│   └── index.py
├── static/
├── templates/
├── app.py
├── requirements.txt
├── vercel.json
├── schema.sql
└── README.md
```

## Important production note

Do not rely on `nexora.db` for the deployed site. Set `DATABASE_URL` to a PostgreSQL database before using registration, profiles, resumes and saved jobs in production.
