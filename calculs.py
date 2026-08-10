from receiver import snmp_walk, snmp_get
from models import Server, Serverstatus, db
from datetime import datetime
import threading
import time
import logging

# Set up logging
logging.basicConfig(filename="logs/loggingss.log" , level=logging.INFO)
logger = logging.getLogger(__name__)

def get_cpu_global(ip):
    
    try:
        oid = ".1.3.6.1.2.1.25.3.3.1.2"
        valeurs = snmp_walk(oid, ip)
        
        if not valeurs:
            return 0.0
        
        # Nettoyer et convertir
        cpu_values = []
        for v in valeurs:
            try:
                v = str(v).strip('"').strip()
                cpu_values.append(int(v))
            except (ValueError, TypeError):
                continue
        
        if not cpu_values:
            return 0.0
        
        # MOYENNE de tous les cœurs (UNIVERSEL)
        return round(sum(cpu_values) / len(cpu_values), 2)
        
    except Exception as e:
        logger.error(f"Error getting CPU for {ip}: {e}")
        return 0.0

def get_ram_usage(ip):
    try:
        oid_type = ".1.3.6.1.2.1.25.2.3.1.3"
        oid_desc = ".1.3.6.1.2.1.25.2.3.1.4"
        oid_size = ".1.3.6.1.2.1.25.2.3.1.5"
        oid_used = ".1.3.6.1.2.1.25.2.3.1.6"
        
        # Récupérer toutes les données
        types = snmp_walk(oid_type, ip)
        descs = snmp_walk(oid_desc, ip)
        sizes = snmp_walk(oid_size, ip)
        useds = snmp_walk(oid_used, ip)
        
        if not sizes or not useds:
            return 0.0
        
        # Parcourir pour trouver la RAM
        for i in range(len(sizes)):
            try:
                if i >= len(types) or i >= len(descs) or i >= len(useds):
                    continue
                
                desc = str(descs[i]).strip('"').strip().lower()
                type_val = str(types[i]).strip('"').strip().lower()
                
                # Détecter la RAM (multiples critères)
                is_ram = (
                    'ram' in desc or
                    'physical memory' in desc or
                    'hrstorageram' in type_val or
                    type_val == '3'
                )
                
                if is_ram:
                    ram_total = int(sizes[i])
                    ram_used = int(useds[i])
                    
                    if ram_total > 0:
                        pourcentage = (ram_used / ram_total) * 100
                        return round(pourcentage, 2)
                        
            except (ValueError, TypeError, IndexError):
                continue
        
        # FALLBACK: prendre le plus grand stockage
        max_size = 0
        max_index = 0
        for i, size in enumerate(sizes):
            try:
                s = int(size)
                if s > max_size:
                    max_size = s
                    max_index = i
            except:
                continue
        
        if max_index < len(useds) and max_size > 0:
            ram_used = int(useds[max_index])
            return round((ram_used / max_size) * 100, 2)
        
        return 0.0
        
    except Exception as e:
        logger.error(f"Error getting RAM for {ip}: {e}")
        return 0.0

def save_single_server_status(app, ip, stop_event):
    """
    Sauvegarde le statut d'un seul serveur en boucle
    """
    with app.app_context():
        while not stop_event.is_set():
            try:
                # Récupérer le serveur
                server = Server.query.filter_by(ip=ip).first()
                if not server:
                    logger.error(f"Server {ip} not found in database")
                    break
                
                # Récupérer les données
                cpu_usage = get_cpu_global(ip)
                ram_usage = get_ram_usage(ip)
                
                # Créer l'enregistrement
                info = Serverstatus(
                    server_id=server.id,
                    cpu=cpu_usage,
                    ram=ram_usage,
                    time=datetime.now()
                )
                
                db.session.add(info)
                db.session.commit()
                logger.info(f"✅ Data saved for server {ip} - CPU: {cpu_usage}%, RAM: {ram_usage}%")
                
            except Exception as e:
                logger.error(f"❌ Error saving data for {ip}: {str(e)}")
                db.session.rollback()
            
            # Attendre avant la prochaine vérification
            time.sleep(5)

def save_all_status(app):
    with app.app_context():
        servers = Server.query.all()
        if not servers:
            logger.warning("No servers found in database")
            return
    
    stop_events = []
    threads = []
    
    # Créer et démarrer un thread par serveur
    for server in servers:
        stop_event = threading.Event()
        stop_events.append(stop_event)
        
        thread = threading.Thread(
            target=save_single_server_status,
            args=(app, server.ip, stop_event),
            daemon=True  # Le thread s'arrêtera quand le programme principal s'arrête
        )
        threads.append(thread)
        thread.start()
        logger.info(f"Started status monitor for server {server.ip}")
    
    logger.info(f"All {len(threads)} server monitors started")
    return stop_events, threads

def stop_all_status(stop_events):
    """
    Arrête tous les threads de monitoring
    """
    for stop_event in stop_events:
        stop_event.set()
    logger.info("All server monitors stopped")

def info_sys(ip):
    try:
        sys= snmp_get('.1.3.6.1.2.1.1.5.0', ip)
        os= snmp_get('.1.3.6.1.2.1.1.1.0', ip)
        upt= snmp_get('.1.3.6.1.2.1.1.3.0', ip)

        # 3. Nombre de ports TCP
        ports_tcp = snmp_walk('.1.3.6.1.2.1.6.13.1.3', ip)
        nbr_tcp = len(ports_tcp)

        # 4. Nombre de ports UDP
        ports_udp = snmp_walk('.1.3.6.1.2.1.7.5.1.2', ip)
        nbr_udp = len(ports_udp)
        logger.info(f"les informations du {ip} ont été récuperer vec succée")
        return [sys, os, upt, nbr_tcp, nbr_udp, ports_tcp, ports_udp]
    except Exception as e:
        logger.error(f"Error getting infos for {ip}: {e}")
        return None