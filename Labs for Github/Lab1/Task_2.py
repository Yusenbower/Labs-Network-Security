from flask import Flask, request, jsonify

app = Flask(__name__)

notes_db = {}
next_id = 1


@app.route('/', methods=['GET'])
def home():
    return "", 200


@app.errorhandler(404)
def not_found(e):
    return "", 404


@app.route('/echo', methods=['GET'])
def json_echo():
    msg = request.args.get('msg', '')
    return jsonify({"msg": msg}), 200


@app.route('/notes', methods=['POST'])
def create_note():
    global next_id

    if request.mimetype != 'application/json':
        return "", 415

    try:
        data = request.get_json(force=True)
    except Exception:
        return "", 400

    if not isinstance(data, dict) or 'text' not in data or not isinstance(data['text'], str):
        return "", 400

    current_id = next_id
    notes_db[current_id] = {"id": current_id, "text": data['text']}
    next_id += 1

    return jsonify({"id": current_id}), 201


@app.route('/notes/<note_id_str>', methods=['GET', 'DELETE'])
def note_detail(note_id_str):
    try:
        note_id = int(note_id_str)
    except ValueError:
        return "", 404

    if note_id not in notes_db:
        return "", 404

    if request.method == 'GET':
        return jsonify(notes_db[note_id]), 200
    elif request.method == 'DELETE':
        del notes_db[note_id]
        return "", 204


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)