# Kisan AI AgroCare web app

This Next.js app provides a dashboard, Plant Doctor chat, crop guidance, and browser-local recent-question history. The Flask application in `..\backend` handles farmer sign-in, verified-evidence retrieval, and answer generation.

## Run locally on Windows

In one PowerShell window, start Flask:

```powershell
cd ..\backend
.\.venv\Scripts\python.exe app.py
```

In another PowerShell window, start Next.js:

```powershell
npm run dev -- --hostname 127.0.0.1 --port 3000
```

Open `http://127.0.0.1:3000`. Sign in to the farmer account through the link on **Profile** before using Plant Doctor or crop guidance. The Next.js API routes forward the browser's Flask session cookie to the backend without exposing backend configuration to client code.

The backend API address defaults to `http://127.0.0.1:5000`. Set `KISAN_API_URL` in the Next.js server environment to use a different backend URL. Set `NEXT_PUBLIC_KISAN_LOGIN_URL` if the farmer login page is hosted elsewhere.

## Available pages

- `/dashboard` — service navigation
- `/plant-doctor` — multilingual chat with optional crop image and returned source citations
- `/diagnosis` — opens the Plant Doctor image/question flow
- `/knowledge` — evidence-grounded crop guidance by soil and season
- `/history` — recent questions saved in the current browser only
- `/profile` — farmer sign-in status and sign-out

The assistant abstains when it cannot retrieve verified agricultural evidence. The history is not synchronized to the backend or other devices.

## Checks

```powershell
npm run lint
npm run build
```
