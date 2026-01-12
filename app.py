#!/usr/bin/env python3
"""
Austen Text Analysis Web Application

Flask-based web interface for visualizing Jane Austen novel analysis.
"""

import json
from pathlib import Path
from flask import Flask, render_template, jsonify, Response

app = Flask(__name__)


@app.route('/favicon.ico')
def favicon():
    """Handle favicon requests to prevent 404 errors."""
    # Return empty response with proper content type
    return Response(status=204)

# Load analysis data
DATA_PATH = Path(__file__).parent / 'data' / 'analysis.json'


def load_data():
    """Load analysis results from JSON file."""
    if DATA_PATH.exists():
        with open(DATA_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    return None


@app.route('/')
def index():
    """Main dashboard page."""
    data = load_data()
    if data is None:
        return render_template('index.html', data=None, error="Analysis data not found. Please run analyze.py first.")
    return render_template('index.html', data=data, error=None)


@app.route('/api/data')
def get_data():
    """API endpoint to get all analysis data."""
    data = load_data()
    if data is None:
        return jsonify({'error': 'Analysis data not found'}), 404
    return jsonify(data)


@app.route('/api/novel/<novel_key>')
def get_novel(novel_key):
    """API endpoint to get data for a specific novel."""
    data = load_data()
    if data is None:
        return jsonify({'error': 'Analysis data not found'}), 404

    if novel_key not in data['novels']:
        return jsonify({'error': 'Novel not found'}), 404

    return jsonify(data['novels'][novel_key])


@app.route('/api/topics')
def get_topics():
    """API endpoint to get topic analysis."""
    data = load_data()
    if data is None:
        return jsonify({'error': 'Analysis data not found'}), 404

    return jsonify({
        'topics': data['topics'],
        'distributions': data['topic_distributions']
    })


@app.route('/api/comparison')
def get_comparison():
    """API endpoint to get cross-novel comparison data."""
    data = load_data()
    if data is None:
        return jsonify({'error': 'Analysis data not found'}), 404

    return jsonify(data['comparison'])


@app.route('/api/characters')
def get_all_characters():
    """API endpoint to get character data across all novels."""
    data = load_data()
    if data is None:
        return jsonify({'error': 'Analysis data not found'}), 404

    characters = {}
    for key, novel_data in data['novels'].items():
        characters[key] = {
            'title': novel_data['metadata']['title'],
            'characters': novel_data['characters']
        }

    return jsonify(characters)


@app.errorhandler(404)
def page_not_found(e):
    """Custom 404 error handler."""
    return jsonify({'error': 'Resource not found', 'status': 404}), 404


if __name__ == '__main__':
    print("Starting Austen Analysis Web Server...")
    print("Visit http://localhost:5000 in your browser")
    print("\nMake sure to run 'python analyze.py' first to generate the data!")
    app.run(debug=True, host='0.0.0.0', port=5000)
