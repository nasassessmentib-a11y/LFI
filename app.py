from flask import Flask, request, render_template, send_file, redirect, url_for
import os
import zipfile
import secrets
import re

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['EXTRACT_FOLDER'] = 'extracted'
app.secret_key = secrets.token_hex(16)

# Create directories if they don't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['EXTRACT_FOLDER'], exist_ok=True)

# Write the flag
FLAG_CONTENT = "spider{h4v3_u_3v3r_w0nd3r_4b0ut_p4th_tr4v3s4l_?}"
with open('flag.txt', 'w') as f:
    f.write(FLAG_CONTENT)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_zip():
    if 'zipfile' not in request.files:
        return redirect(url_for('index'))
    
    file = request.files['zipfile']
    if file.filename == '':
        return redirect(url_for('index'))
    
    if file and file.filename.endswith('.zip'):
        # Generate unique folder for this extraction
        extract_id = secrets.token_hex(8)
        extract_path = os.path.join(app.config['EXTRACT_FOLDER'], extract_id)
        os.makedirs(extract_path, exist_ok=True)
        
        # Save uploaded zip
        zip_path = os.path.join(app.config['UPLOAD_FOLDER'], f'{extract_id}.zip')
        file.save(zip_path)
        
        # Extract only .txt files
        try:
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                for member in zip_ref.namelist():
                    if member.endswith('.txt'):
                        # Vulnerable: No path sanitization
                        zip_ref.extract(member, extract_path)
        except:
            return "Error extracting zip file"
        
        return redirect(url_for('list_files', extract_id=extract_id))
    
    return "Please upload a .zip file"

@app.route('/extracted/<extract_id>')
def list_files(extract_id):
    extract_path = os.path.join(app.config['EXTRACT_FOLDER'], extract_id)
    
    if not os.path.exists(extract_path):
        return "Extraction not found"
    
    # List all .txt files
    txt_files = []
    for root, dirs, files in os.walk(extract_path):
        for file in files:
            if file.endswith('.txt'):
                rel_path = os.path.relpath(os.path.join(root, file), extract_path)
                txt_files.append(rel_path)
    
    return render_template('view.html', 
                         files=txt_files, 
                         extract_id=extract_id,
                         hint="Try exploring different file paths...")

@app.route('/extracted/<extract_id>/view')
def view_file(extract_id):
    # VULNERABLE: Direct file path access without sanitization
    file_path = request.args.get('file', '')
    
    if not file_path:
        return "Please specify a file"
    
    extract_path = os.path.join(app.config['EXTRACT_FOLDER'], extract_id)
    
    # Intentionally vulnerable - no path traversal protection
    requested_file = os.path.join(extract_path, file_path)
    
    # Check if file exists and is .txt (but can be bypassed with path traversal)
    if os.path.exists(requested_file) and requested_file.endswith('.txt'):
        with open(requested_file, 'r') as f:
            content = f.read()
        return f"<h3>File Content:</h3><pre>{content}</pre><br><a href='/extracted/{extract_id}'>Back</a>"
    else:
        return "File not found or not a .txt file"

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)