import subprocess


def snmp_get(oid,ip,COMMUNITY = "public",SNMP_VERSION = "2c"):
    """
    Récupère une valeur SNMP via snmpget et nettoie le résultat
    """
    try:
        cmd = f'snmpget -v {SNMP_VERSION} -c {COMMUNITY} {ip} {oid}'
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=5)
        
        if result.returncode == 0:
            # Nettoyer la valeur
            return clean_snmp_value(result.stdout)
        return "N/A"
    except subprocess.TimeoutExpired:
        return "Timeout"
    except Exception as e:
        return f"Erreur: {str(e)}"

def snmp_walk(oid,ip,COMMUNITY = "public",SNMP_VERSION = "2c"):
    """
    Récupère une liste de valeurs SNMP via snmpwalk et nettoie les résultats
    """
    try:
        cmd = f'snmpwalk -v {SNMP_VERSION} -c {COMMUNITY} {ip} {oid}'
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0:
            values = []
            for line in result.stdout.strip().split('\n'):
                if line:
                    cleaned = clean_snmp_value(line)
                    if cleaned:
                        values.append(cleaned)
            return values
        return []
    except subprocess.TimeoutExpired:
        return ["Timeout"]
    except Exception as e:
        return [f"Erreur: {str(e)}"]

def clean_snmp_value(line):
    """
    Nettoie une ligne SNMP pour n'extraire que la valeur
    Exemple: "iso.3.6.1.2.1.1.5.0 = STRING: \"userver\"" -> "userver"
    """
    try:
        # Extraire après le "="
        if '=' in line:
            value = line.split('=', 1)[1].strip()
            
            # Supprimer les guillemets
            if value.startswith('"') and value.endswith('"'):
                value = value[1:-1]
            
            # Supprimer les types SNMP (STRING:, INTEGER:, Gauge32:, Counter32:, etc.)
            # Exemple: "STRING: \"userver\"" -> "userver"
            if ':' in value:
                # Cas où il y a un type SNMP
                parts = value.split(':', 1)
                if len(parts) == 2 and not parts[0].strip().isdigit():
                    value = parts[1].strip()
                    # Supprimer les guillemets
                    if value.startswith('"') and value.endswith('"'):
                        value = value[1:-1]
            
            return value
        return line
    except:
        return line
