# app.py
# Access Token Generator - Admin Panel with Credits

from flask import Flask, request, jsonify, render_template_string, redirect as flask_redirect, session
import requests
import re
import urllib.parse
import logging
import json
import os
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = 'yuvrajonly_secret_key_2026'
logging.basicConfig(level=logging.DEBUG)

# ========== ADMIN PASSWORD ==========
ADMIN_PASSWORD = "yuvrajonly"

# ========== DATABASE (JSON) ==========
DB_FILE = "users_db.json"

def load_db():
    try:
        with open(DB_FILE, 'r') as f:
            return json.load(f)
    except:
        return {"users": {}, "total_tokens": 0}

def save_db(db):
    with open(DB_FILE, 'w') as f:
        json.dump(db, f, indent=2)

def get_user(username):
    db = load_db()
    return db["users"].get(username)

def create_user(username, password):
    db = load_db()
    if username in db["users"]:
        return False
    db["users"][username] = {
        "password": password,
        "credits": 5,
        "created": str(datetime.now()),
        "total_used": 0
    }
    save_db(db)
    return True

def update_credits(username, amount):
    db = load_db()
    if username in db["users"]:
        db["users"][username]["credits"] += amount
        save_db(db)
        return True
    return False

def deduct_credit(username):
    db = load_db()
    if username in db["users"] and db["users"][username]["credits"] > 0:
        db["users"][username]["credits"] -= 1
        db["users"][username]["total_used"] += 1
        db["total_tokens"] += 1
        save_db(db)
        return True
    return False

# ========== HEADERS WITH COOKIES ==========
HEADERS = {
    "Host": "authgop.garena.com",
    "Connection": "keep-alive",
    "sec-ch-ua-platform": "Linux",
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "sec-ch-ua": '"Chromium";v="146", "Not-A.Brand";v="24", "Google Chrome";v="146"',
    "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8",
    "sec-ch-ua-mobile": "?0",
    "Origin": "https://authgop.garena.com",
    "Sec-Fetch-Site": "same-origin",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Dest": "empty",
    "Referer": "https://authgop.garena.com/universal/register?redirect_uri=https://authgop.garena.com/universal/register",
    "Accept-Encoding": "gzip, deflate, br, zstd",
    "Accept-Language": "en-US,en-IN;q=0.9,en;q=0.8,hi;q=0.7,vi;q=0.6",
    "Cookie": "_ga=GA1.1.868059803.1775926376; _ga_XB5PSHEQB4=GS2.1.s1775926375$o1$g1$t1775926378$j57$l0$h0; datadome=piPnlDyb63lxNPgE~RUOGoABXAAwgxiBV8pMUCVyDvaNK_SK5uvOTRikR~zsTIAAc5En_D133T364K7yxCfNS5YjVc3AKPIKU45GRmXGgJAoBnDU~rQ1xHE4esKMwfrh"
}

# ========== GARENA OAUTH URLS ==========
PROVIDERS = {
    'google': {
        'name': 'Google',
        'icon': 'fab fa-google',
        'color': '#DB4437',
        'url': 'https://auth.garena.com/universal/oauth?platform=8&response_type=code&locale=en-SG&client_id=100067&redirect_uri=https://api.ff.garena.co.id/auth/auth/callback_n?site=https://api-discountstore.gid.recargajogo.com.br/oauth/callback_redirect/'
    },
    'facebook': {
        'name': 'Facebook',
        'icon': 'fab fa-facebook-f',
        'color': '#1877F2',
        'url': 'https://auth.garena.com/universal/oauth?platform=3&response_type=code&locale=en-SG&client_id=100067&redirect_uri=https://api.ff.garena.co.id/auth/auth/callback_n?site=https://api-discountstore.gid.recargajogo.com.br/oauth/callback_redirect/'
    },
    'apple': {
        'name': 'Apple',
        'icon': 'fab fa-apple',
        'color': '#A2AAAD',
        'url': 'https://auth.garena.com/universal/oauth?platform=10&response_type=code&locale=en-SG&client_id=100067&redirect_uri=https://api.ff.garena.co.id/auth/auth/callback_n?site=https://api-discountstore.gid.recargajogo.com.br/oauth/callback_redirect/'
    },
    'x': {
        'name': 'X',
        'icon': 'fab fa-x-twitter',
        'color': '#ffffff',
        'url': 'https://auth.garena.com/universal/oauth?platform=11&response_type=code&locale=en-SG&client_id=100067&redirect_uri=https://api.ff.garena.co.id/auth/auth/callback_n?site=https://api-discountstore.gid.recargajogo.com.br/oauth/callback_redirect/'
    },
    'vk': {
        'name': 'VK',
        'icon': 'fab fa-vk',
        'color': '#0077FF',
        'url': 'https://auth.garena.com/universal/oauth?platform=5&response_type=code&locale=en-SG&client_id=100067&redirect_uri=https://api.ff.garena.co.id/auth/auth/callback_n?site=https://api-discountstore.gid.recargajogo.com.br/oauth/callback_redirect/'
    }
}# ========== FLASK ROUTES ==========

@app.route('/')
def index():
    if 'username' in session:
        user = get_user(session['username'])
        if user:
            return render_template_string(HTML_TEMPLATE, providers=PROVIDERS, 
                                         logged_in=True, 
                                         username=session['username'],
                                         credits=user['credits'])
    return render_template_string(HTML_TEMPLATE, providers=PROVIDERS, 
                                 logged_in=False, username=None, credits=0)

@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    
    user = get_user(username)
    if user and user['password'] == password:
        session['username'] = username
        return jsonify({'success': True, 'credits': user['credits']})
    return jsonify({'success': False, 'error': 'Invalid username or password'})

@app.route('/signup', methods=['POST'])
def signup():
    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    
    if not username or not password:
        return jsonify({'success': False, 'error': 'Username and password required'})
    
    if create_user(username, password):
        session['username'] = username
        return jsonify({'success': True, 'credits': 5})
    return jsonify({'success': False, 'error': 'Username already exists'})

@app.route('/logout')
def logout():
    session.pop('username', None)
    return flask_redirect('/')

@app.route('/generate', methods=['POST'])
def generate_token():
    if 'username' not in session:
        return jsonify({'success': False, 'error': 'Please login first'}), 401
    
    user = get_user(session['username'])
    if not user or user['credits'] <= 0:
        return jsonify({'success': False, 'error': 'Insufficient credits! Contact admin to add more.'}), 400
    
    try:
        data = request.get_json()
        user_input = data.get('eat_token', '').strip()
        
        if not user_input:
            return jsonify({'success': False, 'error': 'Please enter a valid Eat Token or URL'}), 400
        
        eat_token = extract_eat_token(user_input)
        if not eat_token:
            return jsonify({'success': False, 'error': 'Could not extract eat token from the provided input'}), 400
        
        api_url = f"https://ff-jwt-gen-api.lovable.app/api/public/token?eat_token={eat_token}"
        
        response = requests.get(api_url, headers=HEADERS, timeout=30)
        
        if response.status_code == 200:
            try:
                token_data = response.json()
                token_access = token_data.get('token_access', '')
                
                # Deduct credit
                deduct_credit(session['username'])
                user = get_user(session['username'])
                
                return jsonify({
                    'success': True,
                    'eat_token': eat_token,
                    'token_access': token_access,
                    'data': token_data,
                    'credits_left': user['credits']
                })
            except:
                return jsonify({
                    'success': True,
                    'eat_token': eat_token,
                    'data': {'raw_response': response.text}
                })
        else:
            return jsonify({
                'success': False,
                'error': f'API request failed with status {response.status_code}',
                'details': response.text[:500]
            }), 500
            
    except requests.exceptions.Timeout:
        return jsonify({'success': False, 'error': 'Request timed out. Please try again.'}), 504
    except Exception as e:
        return jsonify({'success': False, 'error': f'An error occurred: {str(e)}'}), 500

# ========== ADMIN ROUTES ==========

@app.route('/admin')
def admin_panel():
    if 'username' not in session:
        return flask_redirect('/')
    if session['username'] != 'admin':
        return flask_redirect('/')
    db = load_db()
    return render_template_string(ADMIN_HTML, users=db["users"], total_tokens=db["total_tokens"])

@app.route('/admin/login', methods=['POST'])
def admin_login():
    data = request.get_json()
    password = data.get('password', '').strip()
    if password == ADMIN_PASSWORD:
        session['username'] = 'admin'
        return jsonify({'success': True})
    return jsonify({'success': False, 'error': 'Wrong password'})

@app.route('/admin/add_credits', methods=['POST'])
def admin_add_credits():
    if 'username' not in session or session['username'] != 'admin':
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    
    data = request.get_json()
    username = data.get('username', '').strip()
    amount = int(data.get('amount', 0))
    
    if not username or amount <= 0:
        return jsonify({'success': False, 'error': 'Invalid input'})
    
    if update_credits(username, amount):
        user = get_user(username)
        return jsonify({'success': True, 'credits': user['credits']})
    return jsonify({'success': False, 'error': 'User not found'})

@app.route('/admin/users')
def admin_users():
    if 'username' not in session or session['username'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 401
    db = load_db()
    return jsonify(db["users"])

def extract_eat_token(input_text):
    if input_text.startswith('http://') or input_text.startswith('https://'):
        try:
            parsed = urllib.parse.urlparse(input_text)
            params = urllib.parse.parse_qs(parsed.query)
            if 'eat' in params:
                return params['eat'][0]
            if parsed.fragment:
                fragment_params = urllib.parse.parse_qs(parsed.fragment)
                if 'eat' in fragment_params:
                    return fragment_params['eat'][0]
        except:
            pass
    
    if re.match(r'^[a-fA-F0-9]+$', input_text.strip()):
        return input_text.strip()
    
    match = re.search(r'eat[=:]\s*([a-fA-F0-9]+)', input_text, re.IGNORECASE)
    if match:
        return match.group(1)
    
    match = re.search(r'([a-fA-F0-9]{30,})', input_text)
    if match:
        return match.group(1)
    
    return None

@app.route('/tutorial')
def tutorial():
    return flask_redirect('https://youtu.be/KSDFt7hUrww')

@app.route('/tutorial2')
def tutorial2():
    return flask_redirect('https://youtu.be/2bCPDncIYzo?si=j0mt6er0g7_jZAah')

if __name__ == '__main__':
    # Create admin user if not exists
    db = load_db()
    if 'admin' not in db["users"]:
        db["users"]["admin"] = {
            "password": ADMIN_PASSWORD,
            "credits": 9999,
            "created": str(datetime.now()),
            "total_used": 0
        }
        save_db(db)
    app.run(debug=True, host='0.0.0.0', port=5000)HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
    <title>Access Token Generator</title>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0-beta3/css/all.min.css"/>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; }
        body { background: #0b0e1a; display: flex; justify-content: center; align-items: center; min-height: 100vh; padding: 20px; }
        .container { max-width: 750px; width: 100%; background: #141a2b; border-radius: 28px; padding: 30px 24px; box-shadow: 0 15px 50px rgba(0,0,0,0.7); border: 1px solid #2a3456; }
        .header { text-align: center; margin-bottom: 20px; }
        .header h1 { font-size: 26px; font-weight: 700; background: linear-gradient(135deg, #f7971e, #ffd200); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text; }
        .header .sub { color: #8892b0; font-size: 13px; }
        .user-bar { display: flex; justify-content: space-between; align-items: center; background: #1e2742; padding: 10px 16px; border-radius: 12px; margin-bottom: 16px; }
        .user-bar .info { color: #ccd6f6; font-size: 14px; }
        .user-bar .info span { color: #ffd700; font-weight: 600; }
        .user-bar .btn-logout { background: #ff6b6b; color: #fff; border: none; padding: 6px 14px; border-radius: 8px; cursor: pointer; font-size: 12px; }
        .user-bar .btn-logout:hover { opacity: 0.8; }
        .auth-box { background: #0f1424; border-radius: 16px; padding: 20px; margin-bottom: 20px; border: 1px solid #2a3456; }
        .auth-box .row { display: flex; gap: 10px; flex-wrap: wrap; }
        .auth-box input { flex: 1; padding: 12px 14px; border-radius: 10px; border: 1px solid #2a3456; background: #0b0e1a; color: #ccd6f6; font-size: 14px; min-width: 120px; }
        .auth-box input:focus { outline: none; border-color: #f7971e; }
        .auth-box .btn { padding: 12px 20px; border: none; border-radius: 10px; font-weight: 600; cursor: pointer; transition: all 0.3s; }
        .btn-login { background: linear-gradient(135deg, #f7971e, #ffd200); color: #0b0e1a; }
        .btn-login:hover { transform: translateY(-2px); }
        .btn-signup { background: #2a3456; color: #ccd6f6; }
        .btn-signup:hover { background: #3a4a76; }
        .btn-admin { background: #ffd700; color: #0b0e1a; padding: 6px 14px; border: none; border-radius: 8px; cursor: pointer; font-size: 12px; font-weight: 600; }
        .btn-admin:hover { opacity: 0.8; }
        .provider-grid { display: grid; grid-template-columns: repeat(5, 1fr); gap: 10px; margin: 12px 0; }
        .provider-btn { display: flex; flex-direction: column; align-items: center; justify-content: center; background: #1e2742; border: 1px solid #2a3456; border-radius: 12px; padding: 12px 4px; color: #fff; text-decoration: none; font-size: 11px; transition: all 0.3s; text-align: center; }
        .provider-btn:hover { background: #2a3456; border-color: #f7971e; transform: translateY(-2px); }
        .provider-btn i { font-size: 22px; margin-bottom: 4px; }
        .provider-btn .name { font-size: 10px; font-weight: 500; }
        .provider-btn.google i { color: #DB4437; }
        .provider-btn.facebook i { color: #1877F2; }
        .provider-btn.apple i { color: #A2AAAD; }
        .provider-btn.x i { color: #ffffff; }
        .provider-btn.vk i { color: #0077FF; }
        .safe-note { color: #64ffda; font-size: 12px; text-align: center; margin: 8px 0; background: #0f1a1a; padding: 6px; border-radius: 8px; border: 1px solid #1a3a3a; }
        .input-section textarea { width: 100%; background: #0b0e1a; border: 1px solid #2a3456; border-radius: 12px; padding: 14px 16px; color: #ccd6f6; font-size: 14px; resize: vertical; min-height: 60px; font-family: 'Courier New', monospace; }
        .input-section textarea:focus { outline: none; border-color: #f7971e; }
        .input-hint { color: #4a5478; font-size: 11px; margin-top: 6px; display: block; }
        .generate-btn { width: 100%; background: linear-gradient(135deg, #f7971e, #ffd200); border: none; border-radius: 14px; padding: 16px; font-size: 18px; font-weight: 700; color: #0b0e1a; cursor: pointer; transition: all 0.3s; display: flex; align-items: center; justify-content: center; gap: 10px; margin-top: 12px; }
        .generate-btn:hover { transform: translateY(-2px); box-shadow: 0 8px 30px rgba(247, 151, 30, 0.3); }
        .generate-btn:disabled { opacity: 0.6; cursor: not-allowed; }
        .response-box { margin-top: 20px; background: #0b0e1a; border-radius: 14px; padding: 16px 18px; border: 1px solid #2a3456; display: none; max-height: 600px; overflow: auto; }
        .response-box.show { display: block; }
        .response-box .token-access-box { background: #0f1a1a; border: 2px solid #64ffda; border-radius: 12px; padding: 14px; margin: 12px 0; position: relative; }
        .response-box .token-access-box .label { color: #64ffda; font-size: 13px; font-weight: 600; display: block; margin-bottom: 6px; }
        .response-box .token-access-box .token-value { color: #ffd700; font-size: 14px; word-break: break-all; font-family: 'Courier New', monospace; padding-right: 50px; }
        .copy-btn { position: absolute; right: 10px; top: 50%; transform: translateY(-50%); background: #1e2742; border: 1px solid #64ffda; color: #64ffda; padding: 6px 14px; border-radius: 8px; cursor: pointer; font-size: 12px; transition: all 0.3s; }
        .copy-btn:hover { background: #64ffda; color: #0b0e1a; }
        .response-box .json-display { background: #0f1424; padding: 12px; border-radius: 8px; color: #ccd6f6; font-size: 12px; white-space: pre-wrap; word-break: break-all; font-family: 'Courier New', monospace; border: 1px solid #1e2742; max-height: 250px; overflow: auto; }
        .response-box .error-display { color: #ff6b6b; padding: 10px; background: #1a0e0e; border-radius: 8px; border: 1px solid #ff6b6b33; white-space: pre-wrap; word-break: break-all; }
        .spinner { display: none; width: 20px; height: 20px; border: 3px solid #0b0e1a; border-top: 3px solid #ffd700; border-radius: 50%; animation: spin 0.8s linear infinite; }
        .spinner.active { display: inline-block; }
        @keyframes spin { to { transform: rotate(360deg); } }
        .footer { margin-top: 20px; padding-top: 16px; border-top: 1px solid #1e2742; text-align: center; color: #4a5478; font-size: 12px; }
        .credits-display { color: #64ffda; font-weight: 600; font-size: 18px; }
        @media (max-width: 600px) { .container { padding: 20px 16px; } .provider-grid { grid-template-columns: repeat(3, 1fr); } .auth-box .row { flex-direction: column; } .header h1 { font-size: 20px; } }
        @media (max-width: 400px) { .provider-grid { grid-template-columns: repeat(2, 1fr); } }
    </style>
</head>
<body>
<div class="container">
    <div class="header">
        <h1>🔑 ACCESS GENERATOR</h1>
        <div class="sub">by YUVRAJ</div>
    </div>

    <!-- User Bar -->
    <div class="user-bar">
        <div class="info">
            {% if logged_in %}
                👤 <span>{{ username }}</span> | 💰 Credits: <span class="credits-display">{{ credits }}</span>
            {% else %}
                👤 Not Logged In
            {% endif %}
        </div>
        <div>
            {% if logged_in %}
                {% if username == 'admin' %}
                    <a href="/admin" class="btn-admin"><i class="fas fa-crown"></i> Admin</a>
                {% endif %}
                <a href="/logout" class="btn-logout"><i class="fas fa-sign-out-alt"></i> Logout</a>
            {% endif %}
        </div>
    </div>

    <!-- Login / Signup -->
    {% if not logged_in %}
    <div class="auth-box">
        <div class="row">
            <input type="text" id="loginUser" placeholder="Username" />
            <input type="password" id="loginPass" placeholder="Password" />
            <button class="btn btn-login" onclick="loginUser()">Login</button>
            <button class="btn btn-signup" onclick="signupUser()">Sign Up</button>
        </div>
        <div id="authMsg" style="color:#ff6b6b;font-size:13px;margin-top:8px;"></div>
    </div>
    {% endif %}

    <!-- Providers -->
    <div class="provider-section">
        <div style="color:#8892b0;font-size:13px;font-weight:600;margin-bottom:8px;">
            <i class="fas fa-shield-alt"></i> SELECT PROVIDER & LOGIN
        </div>
        <div class="provider-grid">
            {% for key, provider in providers.items() %}
            <a href="{{ provider.url }}" target="_blank" class="provider-btn {{ key }}">
                <i class="{{ provider.icon }}"></i>
                <span class="name">{{ provider.name }}</span>
            </a>
            {% endfor %}
        </div>
        <div class="safe-note"><i class="fas fa-check-circle"></i> Safe: Official Garena Server</div>
    </div>

    <!-- Input -->
    <div class="input-section">
        <textarea id="eatInput" placeholder="Paste URL or Eat token here..."></textarea>
        <span class="input-hint"><i class="fas fa-info-circle"></i> Paste full URL containing eat= or just the token</span>
    </div>

    <button id="generateBtn" class="generate-btn" onclick="generateToken()">
        <span id="btnText">🚀 GENERATE ACCESS</span>
        <span id="btnSpinner" class="spinner"></span>
    </button>

    <!-- Response -->
    <div id="responseBox" class="response-box">
        <div id="tokenAccessBox" class="token-access-box" style="display:none;">
            <span class="label">🔑 TOKEN ACCESS</span>
            <span class="token-value" id="tokenAccessValue"></span>
            <button class="copy-btn" onclick="copyTokenAccess()">📋 COPY</button>
        </div>
        <div id="responseContent"></div>
    </div>

    <div class="footer">© 2026 YUVRAJ</div>
</div>

<script>
    let currentTokenAccess = '';

    async function loginUser() {
        const username = document.getElementById('loginUser').value.trim();
        const password = document.getElementById('loginPass').value.trim();
        const msg = document.getElementById('authMsg');

        if (!username || !password) {
            msg.textContent = '❌ Please enter username and password';
            return;
        }

        try {
            const res = await fetch('/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username, password })
            });
            const data = await res.json();
            if (data.success) {
                location.reload();
            } else {
                msg.textContent = '❌ ' + data.error;
            }
        } catch (e) {
            msg.textContent = '❌ Error: ' + e.message;
        }
    }

    async function signupUser() {
        const username = document.getElementById('loginUser').value.trim();
        const password = document.getElementById('loginPass').value.trim();
        const msg = document.getElementById('authMsg');

        if (!username || !password) {
            msg.textContent = '❌ Please enter username and password';
            return;
        }

        try {
            const res = await fetch('/signup', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username, password })
            });
            const data = await res.json();
            if (data.success) {
                location.reload();
            } else {
                msg.textContent = '❌ ' + data.error;
            }
        } catch (e) {
            msg.textContent = '❌ Error: ' + e.message;
        }
    }

    async function generateToken() {
        const input = document.getElementById('eatInput').value.trim();
        const btn = document.getElementById('generateBtn');
        const btnText = document.getElementById('btnText');
        const spinner = document.getElementById('btnSpinner');
        const responseBox = document.getElementById('responseBox');
        const responseContent = document.getElementById('responseContent');
        const tokenAccessBox = document.getElementById('tokenAccessBox');
        const tokenAccessValue = document.getElementById('tokenAccessValue');

        responseBox.classList.remove('show');
        responseContent.innerHTML = '';
        tokenAccessBox.style.display = 'none';

        if (!input) {
            responseBox.classList.add('show');
            responseContent.innerHTML = `<div class="error-display">⚠️ Please enter a URL or Eat Token</div>`;
            return;
        }

        btn.disabled = true;
        btnText.textContent = 'GENERATING...';
        spinner.classList.add('active');

        try {
            const res = await fetch('/generate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ eat_token: input })
            });

            const data = await res.json();
            responseBox.classList.add('show');

            if (data.success) {
                if (data.token_access) {
                    currentTokenAccess = data.token_access;
                    tokenAccessBox.style.display = 'block';
                    tokenAccessValue.textContent = data.token_access;
                }

                // Update credits display
                if (data.credits_left !== undefined) {
                    const creditsSpan = document.querySelector('.credits-display');
                    if (creditsSpan) creditsSpan.textContent = data.credits_left;
                }

                const jsonString = JSON.stringify(data.data, null, 2);
                responseContent.innerHTML = `
                    <div style="margin-bottom: 10px; color: #64ffda;">
                        <i class="fas fa-check-circle"></i> Access Token Generated Successfully!
                        ${data.credits_left !== undefined ? `<br/>💰 Credits Left: <strong>${data.credits_left}</strong>` : ''}
                    </div>
                    <div class="json-display">${escapeHtml(jsonString)}</div>
                `;
            } else {
                responseContent.innerHTML = `
                    <div class="error-display">
                        <strong>❌ Error:</strong> ${escapeHtml(data.error)}
                        ${data.details ? `<br/><br/><strong>Details:</strong> ${escapeHtml(data.details)}` : ''}
                    </div>
                `;
            }
        } catch (error) {
            responseBox.classList.add('show');
            responseContent.innerHTML = `
                <div class="error-display">
                    <strong>❌ Error:</strong> ${escapeHtml(error.message)}
                </div>
            `;
        } finally {
            btn.disabled = false;
            btnText.textContent = '🚀 GENERATE ACCESS';
            spinner.classList.remove('active');
        }
    }

    function copyTokenAccess() {
        const tokenValue = document.getElementById('tokenAccessValue').textContent;
        const copyBtn = document.querySelector('.copy-btn');
        
        navigator.clipboard.writeText(tokenValue).then(() => {
            copyBtn.textContent = '✅ COPIED!';
            copyBtn.classList.add('copied');
            setTimeout(() => { copyBtn.textContent = '📋 COPY'; copyBtn.classList.remove('copied'); }, 2000);
        }).catch(() => {
            const textArea = document.createElement('textarea');
            textArea.value = tokenValue;
            document.body.appendChild(textArea);
            textArea.select();
            document.execCommand('copy');
            document.body.removeChild(textArea);
            copyBtn.textContent = '✅ COPIED!';
            setTimeout(() => { copyBtn.textContent = '📋 COPY'; }, 2000);
        });
    }

    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    document.getElementById('eatInput').addEventListener('keydown', function(e) {
        if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); generateToken(); }
    });

    // Enter key for login
    document.getElementById('loginPass').addEventListener('keydown', function(e) {
        if (e.key === 'Enter') { loginUser(); }
    });
</script>
</body>
</html>
'''ADMIN_HTML = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
    <title>Admin Panel</title>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0-beta3/css/all.min.css"/>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; }
        body { background: #0b0e1a; display: flex; justify-content: center; align-items: center; min-height: 100vh; padding: 20px; }
        .container { max-width: 900px; width: 100%; background: #141a2b; border-radius: 28px; padding: 30px 24px; box-shadow: 0 15px 50px rgba(0,0,0,0.7); border: 1px solid #2a3456; }
        .header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; }
        .header h1 { font-size: 26px; font-weight: 700; background: linear-gradient(135deg, #ffd700, #f7971e); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text; }
        .header a { color: #8892b0; text-decoration: none; padding: 8px 16px; border-radius: 8px; background: #1e2742; }
        .header a:hover { background: #2a3456; }
        .stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin-bottom: 24px; }
        .stat-card { background: #1e2742; padding: 16px; border-radius: 12px; text-align: center; }
        .stat-card .num { font-size: 28px; font-weight: 700; color: #ffd700; }
        .stat-card .label { color: #8892b0; font-size: 12px; margin-top: 4px; }
        .add-section { background: #0f1424; border-radius: 16px; padding: 20px; margin-bottom: 24px; border: 1px solid #2a3456; }
        .add-section .row { display: flex; gap: 10px; flex-wrap: wrap; align-items: center; }
        .add-section input { padding: 10px 14px; border-radius: 10px; border: 1px solid #2a3456; background: #0b0e1a; color: #ccd6f6; font-size: 14px; flex: 1; min-width: 120px; }
        .add-section input:focus { outline: none; border-color: #ffd700; }
        .add-section .btn { padding: 10px 24px; border: none; border-radius: 10px; font-weight: 600; cursor: pointer; background: linear-gradient(135deg, #ffd700, #f7971e); color: #0b0e1a; }
        .add-section .btn:hover { transform: scale(1.02); }
        .user-table { width: 100%; border-collapse: collapse; }
        .user-table th { text-align: left; color: #8892b0; font-size: 12px; text-transform: uppercase; padding: 10px 8px; border-bottom: 1px solid #2a3456; }
        .user-table td { padding: 10px 8px; color: #ccd6f6; border-bottom: 1px solid #1e2742; font-size: 13px; }
        .user-table .cred { color: #64ffda; font-weight: 600; }
        .user-table .badge { background: #ffd700; color: #0b0e1a; padding: 2px 10px; border-radius: 12px; font-size: 11px; font-weight: 600; }
        .msg { padding: 10px; border-radius: 8px; margin-bottom: 12px; display: none; }
        .msg.success { display: block; background: #0f1a1a; border: 1px solid #64ffda; color: #64ffda; }
        .msg.error { display: block; background: #1a0e0e; border: 1px solid #ff6b6b; color: #ff6b6b; }
        @media (max-width: 600px) { .stats { grid-template-columns: 1fr; } .add-section .row { flex-direction: column; } .container { padding: 16px; } }
    </style>
</head>
<body>
<div class="container">
    <div class="header">
        <h1><i class="fas fa-crown"></i> Admin Panel</h1>
        <a href="/"><i class="fas fa-arrow-left"></i> Back</a>
    </div>

    <div class="stats">
        <div class="stat-card"><div class="num">{{ users|length }}</div><div class="label">Total Users</div></div>
        <div class="stat-card"><div class="num">{{ total_tokens }}</div><div class="label">Tokens Generated</div></div>
        <div class="stat-card"><div class="num" id="totalCredits">0</div><div class="label">Total Credits</div></div>
    </div>

    <div id="msg" class="msg"></div>

    <div class="add-section">
        <h3 style="color:#ccd6f6;margin-bottom:12px;">➕ Add Credits to User</h3>
        <div class="row">
            <input type="text" id="userInput" placeholder="Username" />
            <input type="number" id="creditInput" placeholder="Amount" value="10" />
            <button class="btn" onclick="addCredits()"><i class="fas fa-plus"></i> Add Credits</button>
        </div>
    </div>

    <h3 style="color:#ccd6f6;margin-bottom:12px;">👥 Users List</h3>
    <table class="user-table">
        <thead>
            <tr><th>Username</th><th>Credits</th><th>Used</th><th>Created</th></tr>
        </thead>
        <tbody>
            {% for username, data in users.items() %}
            <tr>
                <td>{{ username }} {% if username == 'admin' %}<span class="badge">Admin</span>{% endif %}</td>
                <td class="cred">{{ data.credits }}</td>
                <td>{{ data.total_used }}</td>
                <td style="font-size:11px;color:#8892b0;">{{ data.created[:10] }}</td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
</div>

<script>
    // Calculate total credits
    const users = {{ users|tojson }};
    let total = 0;
    for (let u in users) { total += users[u].credits; }
    document.getElementById('totalCredits').textContent = total;

    function showMsg(text, type) {
        const el = document.getElementById('msg');
        el.textContent = text;
        el.className = 'msg ' + type;
        setTimeout(() => { el.className = 'msg'; }, 5000);
    }

    async function addCredits() {
        const username = document.getElementById('userInput').value.trim();
        const amount = parseInt(document.getElementById('creditInput').value);

        if (!username) { showMsg('❌ Please enter a username', 'error'); return; }
        if (!amount || amount <= 0) { showMsg('❌ Please enter a valid amount', 'error'); return; }

        try {
            const res = await fetch('/admin/add_credits', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username, amount })
            });
            const data = await res.json();
            if (data.success) {
                showMsg('✅ Added ' + amount + ' credits to ' + username + '! New balance: ' + data.credits, 'success');
                setTimeout(() => location.reload(), 1500);
            } else {
                showMsg('❌ ' + data.error, 'error');
            }
        } catch (e) {
            showMsg('❌ Error: ' + e.message, 'error');
        }
    }
</script>
</body>
</html>
'''