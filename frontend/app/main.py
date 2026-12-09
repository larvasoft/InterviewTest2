from fastapi import FastAPI
from fastapi.responses import HTMLResponse


app = FastAPI(title="Test2 Frontend", version="0.1.0")


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return """<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Test2</title>
    <style>
      body { font: 16px system-ui, sans-serif; margin: 3rem auto; max-width: 44rem; padding: 0 1rem; }
      code { background: #f1f3f5; padding: .15rem .35rem; }
    </style>
  </head>
  <body>
    <h1>Test2</h1>
    <p>FastAPI frontend is running.</p>
    <p>Backend status: <strong id="backend-status">Checking…</strong></p>
    <script>
      fetch('/api/health')
        .then((response) => {
          if (!response.ok) throw new Error('Backend returned ' + response.status);
          return response.json();
        })
        .then((result) => {
          document.getElementById('backend-status').textContent = result.status;
        })
        .catch(() => {
          document.getElementById('backend-status').textContent = 'Unavailable';
        });
    </script>
  </body>
</html>"""
