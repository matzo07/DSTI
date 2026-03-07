import os
import psycopg2
from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)

# ==========================================
# CONFIGURATION DE LA BASE DE DONNÉES
# ==========================================
# Cette variable ira chercher l'URL de connexion (Neon.tech) que l'on mettra sur Render
DATABASE_URL = os.environ.get('DATABASE_URL')

# Les matières de votre département
MATIERES = {
    'physique': 'Physique',
    'chimie': 'Chimie',
    'informatique': 'Informatique',
    'maths': 'Mathématiques'
}

def get_db_connection():
    """Établit la connexion sécurisée à PostgreSQL (Neon.tech)."""
    # sslmode='require' est obligatoire pour les connexions cloud modernes
    return psycopg2.connect(DATABASE_URL, sslmode='require')

def init_db():
    """Vérifie si la table existe au démarrage et la crée si nécessaire."""
    if not DATABASE_URL:
        print("Avertissement : DATABASE_URL n'est pas configurée.")
        return
        
    try:
        conn = get_db_connection()
        c = conn.cursor()
        # En PostgreSQL, l'auto-incrémentation se fait avec SERIAL
        c.execute('''CREATE TABLE IF NOT EXISTS posts
                     (id SERIAL PRIMARY KEY,
                      matiere TEXT,
                      content TEXT,
                      parent_id INTEGER,
                      timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
        conn.commit()
        conn.close()
        print("Base de données initialisée avec succès !")
    except Exception as e:
        print(f"Erreur lors de l'initialisation de la DB : {e}")

# Exécute la vérification de la table au lancement de l'application
init_db()

# ==========================================
# ROUTES DE L'APPLICATION
# ==========================================

@app.route('/')
def index():
    return render_template('index.html', matieres=MATIERES)

@app.route('/matiere/<slug>', methods=['GET', 'POST'])
def matiere(slug):
    if slug not in MATIERES:
        return "Matière inconnue", 404

    # On ouvre la connexion au moment où quelqu'un visite la page
    conn = get_db_connection()
    c = conn.cursor()

    if request.method == 'POST':
        content = request.form.get('content')
        parent_id = request.form.get('parent_id')
        
        # Sécurité pour éviter d'insérer une chaîne de caractères vide à la place d'un entier
        if not parent_id:
            parent_id = None

        if content:
            # ⚠️ Très important : on utilise %s avec PostgreSQL (et non pas ?)
            c.execute("INSERT INTO posts (matiere, content, parent_id) VALUES (%s, %s, %s)", 
                      (slug, content, parent_id))
            conn.commit()
            
        conn.close() # On ferme avant de rediriger
        return redirect(url_for('matiere', slug=slug))

    # --- Lecture des messages ---
    # 1. On récupère les questions principales (celles qui n'ont pas de parent_id)
    c.execute("SELECT * FROM posts WHERE matiere=%s AND parent_id IS NULL ORDER BY id DESC", (slug,))
    questions_raw = c.fetchall()
    
    discussions = []
    # 2. Pour chaque question, on va chercher les réponses associées
    for q in questions_raw:
        q_id = q[0]
        c.execute("SELECT * FROM posts WHERE parent_id=%s ORDER BY id ASC", (q_id,))
        reponses = c.fetchall()
        discussions.append({'question': q, 'reponses': reponses})

    conn.close() # On n'oublie jamais de fermer la connexion !
    return render_template('subject.html', nom_matiere=MATIERES[slug], slug=slug, discussions=discussions)

if __name__ == '__main__':
    app.run(debug=True)
