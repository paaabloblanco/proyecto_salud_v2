# Planificador de comidas para jugadores de futsal

App web que genera un plan semanal de comidas para jugadores de futsal adultos, de amateurs a profesionales, según su calendario de entrenos y partidos. Los objetivos nutricionales los calcula el código a partir de guías publicadas, y los menús salen de un catálogo de platos con nutrientes de la tabla CIQUAL 2025 (Anses). La conexión del catálogo con la web está en curso: de momento, los menús de la web los propone la IA y el código verifica los totales.

Ver `CLAUDE.md` para la visión y `docs/estado.md` para el estado actual.

> Orientación general. No sustituye a un dietista-nutricionista.

## Puesta en marcha (Windows)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env      # y pon tu clave en .env
uvicorn app.main:app --reload
```

Abre http://127.0.0.1:8000. Para los tests: `pytest -v`.

Para ver los platos del catálogo y cómo queda un día de cada tipo, sin IA ni internet:

```powershell
python -m scripts.ver_platos 70 avena   # 70 kg, sin avena
```
