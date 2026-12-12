import pandas as pd
import firebase_admin
from firebase_admin import credentials, firestore

# 1. Conectar a Firebase usando tu archivo NtF-firKey.json
cred = credentials.Certificate("NtF-firKey.json")
firebase_admin.initialize_app(cred)
db = firestore.client()

# 2. Leer tu archivo netflix_titles.csv y limpiar filas sin director
df = pd.read_csv("netflix_titles.csv")
df = df.dropna(subset=["title", "listed_in", "director", "country"]).head(25)

# 3. Subir los 25 registros a la colección 'movies'
coleccion = db.collection("movies")
contador = 0

for _, fila in df.iterrows():
    documento = {
        "name": str(fila["title"]).strip(),
        "genre": str(fila["listed_in"]).strip(),
        "director": str(fila["director"]).strip(),
        "company": str(fila["country"]).strip()  # Usamos el país/productora disponible en el CSV
    }
    coleccion.add(documento)
    contador += 1

print(f"Se insertaron {contador} películas en la colección 'movies' de Firestore.")
