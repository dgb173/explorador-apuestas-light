import os
from flask import Flask, render_template, request, jsonify
from pathlib import Path
import sys
import datetime

# --- CONFIGURACIÓN DE RUTAS ---
_src_dir = Path(__file__).resolve().parent / 'src'
sys.path.insert(0, str(_src_dir))

# Configuración de puerto para Render
PORT = int(os.environ.get("PORT", 5000))

from modules import data_manager
from modules.pattern_search import explore_matches

app = Flask(__name__, 
            template_folder='src/templates',
            static_folder='src/static')

@app.route('/')
@app.route('/explorador')
def explorador():
    """Vista principal del Explorador."""
    return render_template('explorer.html')

@app.route('/api/explorer_search', methods=['POST'])
def api_explorer_search():
    """API para buscar partidos en el histórico."""
    try:
        data = request.json
        filters = data.get('filters', {})
        
        # Límites de seguridad para la RAM de Render (512MB)
        try:
            req_limit = int(filters.get('limit', 2000))
        except (TypeError, ValueError):
            req_limit = 2000
        filters['limit'] = max(1, min(req_limit, 5000))

        ah_filter = filters.get('handicap')
        if ah_filter in (None, ''):
            ah_filter = filters.get('exact_handicap')

        # Cargar datos desde SQL
        history_data = data_manager.load_explorer_matches(ah_filter, scan_limit=3000)
            
        if not history_data:
             return jsonify({'results': [], 'message': 'No hay histórico disponible.'})
            
        results = explore_matches(history_data, filters=filters)
        
        return jsonify({'results': results})
    except Exception as e:
        print(f"Error en explorer search: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/get_match_detail/<match_id>')
def get_match_detail(match_id):
    """Obtiene el detalle completo de un partido por su ID."""
    try:
        # Buscamos en todos los buckets
        match = data_manager.load_all_matches() # Nota: Podría optimizarse
        found = next((m for m in match if str(m.get('match_id')) == str(match_id)), None)
        
        if found:
            return jsonify(found)
        return jsonify({'error': 'Partido no encontrado'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=PORT)
