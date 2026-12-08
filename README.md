# Tablero de asteroides cercanos a la Tierra — NASA NeoWs

Emiliano Rivas de la Vega · IDIA-223 · 125053518
Herramientas de Visualización · Unidad III

Tablero publicado en Streamlit que consume en vivo la API de la
evaluación, la Práctica 12: NASA Open APIs — NeoWs (Near Earth
Object Web Service), endpoint Browse
`https://api.nasa.gov/neo/rest/v1/neo/browse`.

## Qué hace

Consulta las 15 primeras páginas de Browse (20 asteroides por
página, 300 asteroides), aplana sus acercamientos y deja
6 207 acercamientos utilizables (265 asteroides con acercamiento).

Tiene 3 controles en la barra lateral que sí cambian lo que se
muestra (peligrosidad, tamaño y rango de años), 4 indicadores
arriba con `st.metric`, 4 gráficas de 4 tipos de pregunta
(distribución, comparación, relación y evolución), y tablas de
los 10 asteroides más grandes y los 10 acercamientos más cercanos,
con descarga en CSV de los datos filtrados.

La consulta a la API va dentro de una función con
`@st.cache_data`, para que mover un control no dispare una
petición nueva. Si falta el token, si la API responde mal o si
no hay datos en el rango elegido, el tablero lo dice con un
mensaje claro y se detiene, no truena con pantalla roja.

## El token

La llave se pide gratis y al momento en https://api.nasa.gov/

El token **nunca** va en el código ni se sube a GitHub. Vive en
`.streamlit/secrets.toml` con la línea:

```toml
mi_token = "tu-llave"
```

Ese archivo está en el `.gitignore` y no se sube. Al publicar,
se pega esa misma línea en la configuración de la app en
Streamlit Cloud, sección Secrets. El código no cambia entre
un lado y el otro: `TOKEN = st.secrets["mi_token"]`.

El archivo `secrets.toml.ejemplo` trae la forma, sin el valor,
para que quien clone el proyecto sepa qué configuración necesita.

## Cómo correrlo

```bash
pip install -r requirements.txt
streamlit run dashboard_nasa.py
```

## Archivos

- `dashboard_nasa.py` — el tablero en Streamlit
- `requirements.txt` — lo que hay que instalar
- `.gitignore` — no sube el token, venv, `__pycache__` ni CSV
- `secrets.toml.ejemplo` — forma del token, sin el valor
- `README.md` — este archivo
