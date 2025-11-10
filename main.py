from flask import Flask, request, jsonify, send_from_directory
import requests
import base64
from io import BytesIO
from PIL import Image
import os

app = Flask(__name__, static_folder='.')

# ТВОИ КЛЮЧИ (вставь сюда!)
LOGMEAL_KEY = "твой_logmeal_key"
SPOONACULAR_KEY = "твой_spoonacular_key"

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/<path:path>')
def static_files(path):
    return send_from_directory('.', path)

@app.route('/analyze', methods=['POST'])
def analyze():
    try:
        file = request.files['image']
        img = Image.open(file.stream).convert('RGB')
        buffered = BytesIO()
        img.save(buffered, format="JPEG", quality=85)
        img_str = base64.b64encode(buffered.getvalue()).decode()

        # LogMeal
        logmeal_resp = requests.post(
            'https://api.logmeal.es/v2/image/segmentation/complete',
            json={'api_key': LOGMEAL_KEY, 'image': img_str},
            timeout=10
        )

        products = []
        if logmeal_resp.status_code == 200:
            data = logmeal_resp.json()
            for item in data.get('recognition_results', []):
                name = item.get('name', {})
                ru = name.get('ru') or name.get('en', 'неизвестно')
                products.append(ru.capitalize())

        # Spoonacular (если есть продукты)
        recipes = []
        if products and SPOONACULAR_KEY != "твой_spoonacular_key":
            spoon_resp = requests.get(
                'https://api.spoonacular.com/recipes/findByIngredients',
                params={
                    'apiKey': SPOONACULAR_KEY,
                    'ingredients': ','.join(products[:5]),
                    'number': 3,
                    'language': 'ru'
                },
                timeout=10
            )
            if spoon_resp.status_code == 200:
                for r in spoon_resp.json():
                    steps = [s['step'] for s in r.get('analyzedInstructions', [[]])[0].get('steps', [])[:5]]
                    recipes.append({
                        'title': r['title'],
                        'steps': steps or ['Рецепт в разработке']
                    })

        return jsonify({'products': products[:10], 'recipes': recipes})

    except Exception as e:
        return jsonify({'products': ['Ошибка: ' + str(e)], 'recipes': []})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
