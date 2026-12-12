import streamlit as st
import pandas as pd
import firebase_admin
from firebase_admin import credentials, firestore
import psycopg2

# Configuración general de la página
st.set_page_config(page_title="Netflix Dashboard & Libro de Visitas", layout="wide")

# --- CONEXIÓN A FIRESTORE ---
@st.cache_resource
def init_firestore():
    if not firebase_admin._apps:
        cred_dict = dict(st.secrets["firebase"])
        cred = credentials.Certificate(cred_dict)
        firebase_admin.initialize_app(cred)
    return firestore.client()

db = init_firestore()

# --- PUNTO 4: LEER REGISTROS DE FIRESTORE AL ARRANQUE ---
@st.cache_data(ttl=60)
def cargar_peliculas():
    docs = db.collection("movies").stream()
    lista_movies = []
    for doc in docs:
        data = doc.to_dict()
        lista_movies.append({
            "name": data.get("name", ""),
            "genre": data.get("genre", ""),
            "director": data.get("director", ""),
            "company": data.get("company", "")
        })
    return pd.DataFrame(lista_movies)

df_movies = cargar_peliculas()

# --- CONEXIÓN A POSTGRESQL (AIVEN) ---
def get_pg_connection():
    return psycopg2.connect(st.secrets["POSTGRES_URI"])

# --- TÍTULO PRINCIPAL ---
st.title("🎬 Dashboard de Filmes - Netflix (Firestore & PostgreSQL)")

# ==========================================
# SIDEBAR: CONTROLES Y FORMULARIOS
# ==========================================
st.sidebar.header("Panel de Control")

# PUNTO 5: Checkbox para visualizar todos los filmes
mostrar_todos = st.sidebar.checkbox("Mostrar todos los filmes")

st.sidebar.divider()

# PUNTO 6: Buscar filmes por título ("que contenga", sin importar mayúsculas/minúsculas)
st.sidebar.subheader("🔍 Buscar por Título")
titulo_busqueda = st.sidebar.text_input("Título del filme:")
btn_buscar_titulo = st.sidebar.button("Buscar filme")

st.sidebar.divider()

# PUNTO 7: Filtrar por director con selectbox y botón de comando
st.sidebar.subheader("🎥 Filtrar por Director")
directores_unicos = sorted(df_movies["director"].dropna().unique().tolist()) if not df_movies.empty else []
director_seleccionado = st.sidebar.selectbox("Selecciona un director:", directores_unicos)
btn_filtrar_director = st.sidebar.button("Filtrar por director")

st.sidebar.divider()

# PUNTO 8: Formulario para insertar un nuevo filme en Firestore
st.sidebar.subheader("➕ Agregar Nuevo Filme")
with st.sidebar.form("form_nuevo_filme", clear_on_submit=True):
    nuevo_name = st.text_input("Nombre (name):")
    nuevo_genre = st.text_input("Género (genre):")
    nuevo_director = st.text_input("Director (director):")
    nuevo_company = st.text_input("Compañía / País (company):")
    submit_filme = st.form_submit_button("Guardar filme")

    if submit_filme:
        if nuevo_name and nuevo_director:
            db.collection("movies").add({
                "name": nuevo_name.strip(),
                "genre": nuevo_genre.strip(),
                "director": nuevo_director.strip(),
                "company": nuevo_company.strip()
            })
            st.cache_data.clear()
            st.sidebar.success(f"¡Filme '{nuevo_name}' agregado con éxito!")
            st.rerun()
        else:
            st.sidebar.warning("Por favor ingresa al menos el nombre y el director.")

st.sidebar.divider()

# PUNTOS 11 y 12: Libro de visitas con PostgreSQL
st.sidebar.subheader("📖 Libro de Visitas (PostgreSQL)")
with st.sidebar.form("form_visitas", clear_on_submit=True):
    visitante_email = st.text_input("Correo electrónico (email):")
    visitante_comment = st.text_area("Comentario (comment):")
    submit_visita = st.form_submit_button("Registrar comentario")

    if submit_visita:
        if visitante_email and visitante_comment:
            try:
                conn = get_pg_connection()
                cur = conn.cursor()
                cur.execute(
                    "INSERT INTO people (email, comment) VALUES (%s, %s)",
                    (visitante_email.strip(), visitante_comment.strip())
                )
                conn.commit()
                cur.close()
                conn.close()
                st.sidebar.success("¡Comentario registrado en PostgreSQL!")
            except Exception as e:
                st.sidebar.error(f"Error al guardar en PostgreSQL: {e}")
        else:
            st.sidebar.warning("Completa tu correo y comentario.")

btn_ver_comentarios = st.sidebar.button("Ver comentarios de visitantes")

# ==========================================
# ÁREA PRINCIPAL: VISUALIZACIÓN DE RESULTADOS
# ==========================================

# Resultado Punto 5: Mostrar todos los filmes
if mostrar_todos:
    st.header("📋 Todos los filmes recuperados")
    st.dataframe(df_movies, use_container_width=True)

# Resultado Punto 6: Búsqueda por título
if btn_buscar_titulo:
    st.header(f"🔎 Resultados de búsqueda para: '{titulo_busqueda}'")
    if titulo_busqueda.strip():
        filtrados_titulo = df_movies[
            df_movies["name"].str.contains(titulo_busqueda.strip(), case=False, na=False)
        ]
        st.write(f"**Total de filmes encontrados:** {len(filtrados_titulo)}")
        st.dataframe(filtrados_titulo, use_container_width=True)
    else:
        st.warning("Escribe parte del título antes de presionar Buscar.")

# Resultado Punto 7: Filtro por director
def filtrar_por_director(df, director):
    return df[df["director"] == director]

if btn_filtrar_director:
    st.header(f"🎬 Filmes dirigidos por: {director_seleccionado}")
    filtrados_dir = filtrar_por_director(df_movies, director_seleccionado)
    st.metric(label="Total de filmes encontrados", value=len(filtrados_dir))
    st.dataframe(filtrados_dir, use_container_width=True)

# Resultado Punto 12: Visualizar comentarios de PostgreSQL
if btn_ver_comentarios:
    st.header("💬 Comentarios del Libro de Visitas")
    try:
        conn = get_pg_connection()
        df_comentarios = pd.read_sql_query("SELECT email, comment FROM people;", conn)
        conn.close()
        if df_comentarios.empty:
            st.info("Aún no hay comentarios registrados en el libro de visitas.")
        else:
            st.dataframe(df_comentarios, use_container_width=True)
    except Exception as e:
        st.error(f"Error al leer comentarios de PostgreSQL: {e}")
