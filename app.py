import os
import psycopg2
from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)

# Récupérer l'URL de la base de données fournie par l'hébergeur
# Si on est en local, on plantera, mais c'est normal pour l'instant
DATABASE_URL = os.environ.get('DATABASE_URL')

MATIERES = {
    'physique': 'Physique',
    'chimie': 'Chimie',
    'informatique': 'Informatique',
    'maths': 'Mathématiques'
}

def get_db_connection():
    conn = psycopg2.connect(DATABASE_URL, sslmode='require')
    return conn

def init_db():
    conn = get_db_connection()
    c = conn.cursor()
    # Note : SERIAL remplace AUTOINCREMENT en PostgreSQL
    c.execute('''CREATE TABLE IF NOT EXISTS posts
                 (id SERIAL PRIMARY KEY,
                  matiere TEXT,
                  content TEXT,
                  parent_id INTEGER,
                  timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    conn.commit()
    conn.close()

# On ne lance init_db() que si on est sûr d'être connecté, on verra ça plus tard

# Initialiser la DB au lancement
init_db()


@app.route('/')
def index():
    return render_template('index.html', matieres=MATIERES)


@app.route('/matiere/<slug>', methods=['GET', 'POST'])
def matiere(slug):
    if slug not in MATIERES:
        return "Matière inconnue", 404

    conn = get_db_connection()
    c = conn.cursor()

    if request.method == 'POST':
        content = request.form.get('content')
        parent_id = request.form.get('parent_id')  # Si c'est une réponse

        if content:
            c.execute("INSERT INTO posts (matiere, content, parent_id) VALUES (%s, %s, %s)",
                      (slug, content, parent_id))
            conn.commit()
        return redirect(url_for('matiere', slug=slug))

    # Récupérer les questions (posts sans parent)
    c.execute("SELECT * FROM posts WHERE matiere=? AND parent_id IS NULL ORDER BY id DESC", (slug,))
    questions_raw = c.fetchall()

    # Structurer les données pour l'affichage (Question + Ses réponses)
    discussions = []
    for q in questions_raw:
        q_id = q[0]
        # Récupérer les réponses pour cette question
        c.execute("SELECT * FROM posts WHERE parent_id=? ORDER BY id ASC", (q_id,))
        reponses = c.fetchall()
        discussions.append({'question': q, 'reponses': reponses})

    conn.close()
    return render_template('subject.html', nom_matiere=MATIERES[slug], slug=slug, discussions=discussions)


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)