from flask import Flask, render_template, request, redirect, jsonify, session, url_for
from models import Server, Serverstatus, Dailycheck, Users, db
from calculs import save_all_status, stop_all_status, info_sys
from datetime import datetime, date
from functools import wraps
import hashlib
import threading
import atexit
import logging


logging.basicConfig(filename="logs/loggingss.log", level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

app.secret_key="the_dragon_slayer"

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///supervision.db'
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

COMMUNITY = "public"
SNMP_VERSION = "2c"


db.init_app(app)  # pour lier la base de données à l'application

with app.app_context():
    db.create_all()
    # Créer un utilisateur admin pour avoir l'accés à l'interface
    if not Users.query.filter_by(username='admin').first():
        admin = Users(
            username='admin',
            password=hashlib.sha256('admin'.encode()).hexdigest(),
            email='admin@example.com',
            role='admin'
        )
        db.session.add(admin)
        db.session.commit()





# Variables globales pour contrôler les threads
stop_events = []
monitor_threads = []

def start_monitoring():
    """Démarre le monitoring des serveurs"""
    global stop_events, monitor_threads
    with app.app_context():
        # Démarrer les threads de monitoring
        stop_events, monitor_threads = save_all_status(app)
        logger.info("Server monitoring started")

def stop_monitoring():
    """Arrête le monitoring des serveurs"""
    global stop_events
    if stop_events:
        stop_all_status(stop_events)
        logger.info("Server monitoring stopped")

# Démarrer le monitoring au lancement
# Utiliser un thread pour ne pas bloquer le démarrage de l'app
def init_monitoring():
    # Attendre que l'app soit complètement démarrée
    import time
    time.sleep(1)
    start_monitoring()

monitoring_init_thread = threading.Thread(target=init_monitoring, daemon=True)
monitoring_init_thread.start()

# Arrêter le monitoring à la fermeture
atexit.register(stop_monitoring)



def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)

    return decorated

@app.route('/login', methods=['GET', 'POST'])
def login():
    if session.get("logged_in"):
        return redirect(url_for("index"))

    if request.method == 'POST':

        username = request.form.get('username')
        passwd = request.form.get('password')

        user=Users.query.filter_by(username=username).first()
        if user and user.password==hashlib.sha256(passwd.encode()).hexdigest():
            session['username'] = username
            session['role'] = user.role
            session["logged_in"] = True
            session["user_id"] = user.id

            next_page = session.pop('next', url_for('index'))
            logger.info(f"{username} est connécté")
            return redirect(next_page)
        else:
            # En cas d'erreur, afficher le formulaire avec un message
            logger.error("ereur de connexion identifiants incorrects")
            return render_template("login.html", error="Identifiants incorrects")
        
    else: return render_template("login.html")

@app.route('/logout')
def logout():
    user=session.get("username")
    # SUPPRIMER toutes les données de session
    session.clear()
    # OU supprimer des données spécifiques
    # session.pop('user_id', None)
    # session.pop('username', None)
    logger.info(f" l'utilisateur {user} est deconnecté")
    return redirect(url_for('login'))

@app.route('/', methods=['GET', 'POST'])
@login_required
def index():
    user=session.get("username")
    role = session.get("role")=='admin'
    if request.method == 'POST':
        if not role:
            return "Accés interdit"
        else:
            ip_address = request.form['ip']
            existing = Server.query.filter_by(ip=ip_address).first()
            if existing:
                return render_template("index.html", servers=Server.query.all(), error="Cette IP existe déjà")
            new_server = Server(ip=ip_address)
            try:
                db.session.add(new_server)
                db.session.commit()
                logger.info(f" l'adresse {ip_address} a été ajouté.")
                return redirect('/')
            except Exception as e:
                return f"Erreur lors de l'ajout: {str(e)}"
    else:
        cejour=date.today()
        servers = Server.query.all()
        for server in servers:
            server.today_check = Dailycheck.query.filter_by(
                server_id=server.id,
                date=cejour
            ).first()
        return render_template("index.html", servers=servers, date=cejour, role=role, user=user)



@app.route('/monitoring/<int:id>')
@login_required
def monitor(id):
    role = session.get("role")=='admin'
    user=session.get("username")
    cejour=date.today()
    server = Server.query.get_or_404(id)
    statuses = Serverstatus.query.filter_by(server_id=server.id).order_by(Serverstatus.time.desc()).all()
    infos = info_sys(server.ip)
    return render_template("monitoring.html", server=server, statuses=statuses, date=cejour, infos=infos, role=role, user=user)



@app.route('/delete_ip/<int:id>')
@login_required
def delete_server(id):
    role = session.get("role")=="admin"
    if not role:
        return "Accés interdit"
    server = Server.query.get_or_404(id)
    ip=server.ip
    try:
        # Supprimer également tous les statuts associés
        Serverstatus.query.filter_by(server_id=id).delete()
        db.session.delete(server)
        db.session.commit()
        logger.info(f"l'appareil {ip} a été supprimé")
        return redirect('/')
    except Exception as e:
        return f'Erreur lors de la suppression: {str(e)}'

@app.route('/daily/<int:id>', methods=['POST'])
@login_required
def dailycheck(id):
    user=session.get("username")
    server = Server.query.get_or_404(id)
    
    # Récupérer les valeurs du formulaire
    check = request.form.get('check') == 'on' if 'check' in request.form else False
    status = request.form.get('status')
    status_value = status == 'True' if status else False

    
    # Chercher ou créer le daily check d'aujourd'hui
    today = date.today()
    daily = Dailycheck.query.filter_by(server_id=server.id, date=today).first()
    
    if not daily:
        daily = Dailycheck(server_id=server.id, date=datetime.now())
        db.session.add(daily)
    
    # Mettre à jour les valeurs
    if 'check' in request.form:
        daily.check = check
    db.session.commit()
    logger.info(f"l'appareil {server.ip} a été verifié par {user} ")
    
    if status is not None:
        daily.status = status_value
    db.session.commit()
    logger.info(f"l'appareil {server.ip} a été evalué par {user} ")

    return redirect('/')


@app.route('/manage')
@login_required
def manage():
    user=session.get("username")
    role = session.get("role")=="admin"
    if not role:
        return "Accés interdit"
    users=Users.query.all()
    return render_template('manage.html',users=users, role=role, user=user)


@app.route('/delete_user/<int:id>')
@login_required
def delete_user(id):
    user=session.get("username")
    role = session.get("role")=="admin"
    if not role:
        return "Accés interdit"
    user_to_delete=Users.query.get_or_404(id)
    try:
        db.session.delete(user_to_delete)
        db.session.commit()
        logger.info(f"l'utilisateur {user_to_delete} a été supprimé par {user}")
        return redirect('/manage')
    except:
        logger.error(f"ereur lors de la suppression de l'utilisateur {user_to_delete} par {user}")
        return "error"
    
@app.route('/update/<int:id>', methods=['GET', 'POST'])
@login_required
def update(id):
    s_user=session.get("username")
    role = session.get("role")=="admin"
    if not role:
        return "Accés interdit"
    user = Users.query.get_or_404(id)
    if request.method=='POST':
        user.username = request.form['username']
        user.email = request.form['email']
        user.role = request.form['role']
        new_password = request.form['password']
        if new_password and new_password.strip():
            user.password = hashlib.sha256(new_password.encode()).hexdigest()
        try:
            db.session.commit()
            logger.info(f"les infos de {user} a été modifier par {s_user}")
            return redirect('/manage')
        except:
            logger.error(f"ereur lors de la modification des infos de {user} par {s_user}")
            return 'error'
    else:
        return render_template('update.html',user=user, s_user=s_user, role=role )

@app.route('/add_user', methods=['GET', 'POST'])
@login_required
def add_user():
    s_user=session.get("username")
    role = session.get("role")=="admin"
    if not role:
        return "Accés interdit"
    if request.method=='POST':
        new_user =Users(
        username = request.form['username'],
        password = hashlib.sha256(request.form['password'].encode()).hexdigest(),
        email = request.form['email'],
        role = request.form['role']
        )
        try:
            db.session.add(new_user)
            db.session.commit()
            logger.info(f"l'utilisateur {new_user} a été ajouté par {s_user}")
            return redirect('/manage')
        except:
            logger.error(f"ereur lors de l'adition de l'utilisateur {new_user} par {s_user}")
            return 'error'
    else:
        return render_template('add_user.html', role=role, s_user=s_user)





@app.route('/api/servers', methods=['GET'])
@login_required
def get_servers():
    servers = Server.query.all()
    return jsonify([s.to_dict() for s in servers])


@app.route('/api/servers/<int:id>/status', methods=['GET'])
@login_required
def get_server_status(id):
    server = Server.query.get_or_404(id)
    statuses = Serverstatus.query.filter_by(server_id=server.id).order_by(Serverstatus.time.desc()).limit(50).all()
    return jsonify([s.to_dict() for s in statuses])


@app.route('/api/status/<int:id>', methods=['GET'])
@login_required
def get_status_data(id):
    server = Server.query.get_or_404(id)
    statuses = Serverstatus.query.filter_by(server_id=server.id)\
        .order_by(Serverstatus.time.desc()).limit(50).all()
    
    # Inverser pour avoir l'ordre chronologique
    statuses_reversed = list(reversed(statuses))
    
    return jsonify({
        'times': [s.time.strftime('%H:%M:%S') for s in statuses_reversed],
        'cpu': [s.cpu for s in statuses_reversed],
        'ram': [s.ram for s in statuses_reversed],
    })


@app.route('/api/last_status/<int:id>', methods=['GET'])
@login_required
def get_last_status(id):
    server = Server.query.get_or_404(id)
    last = Serverstatus.query.filter_by(server_id=server.id)\
        .order_by(Serverstatus.time.desc()).first()
    
    if last:
        return jsonify({
            'cpu': last.cpu,
            'ram': last.ram,
            'time': last.time.strftime('%H:%M:%S')
        })
    return jsonify({'cpu': 0, 'ram': 0})


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)