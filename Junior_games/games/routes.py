import os
from flask import Blueprint, render_template, request, redirect, url_for, current_app, session, flash
from werkzeug.utils import secure_filename
from .models import Jogo, Carrinho, Pedido, ItemPedido, User
from .extensions import db
from sqlalchemy.orm import joinedload
import random
import string
from datetime import datetime, timezone, timedelta
from functools import wraps # Necessário para o decorador de login

# Blueprint único
app_routes = Blueprint('app_routes', __name__)

# -------------------------------
# Gerenciamento de Sessão e Guest
# -------------------------------
def get_current_user():
    """Retorna o admin, cliente ou guest corretamente."""
    # Se for admin logado, retorna o próprio admin
    if session.get('is_admin') and session.get('user_id'):
        return User.query.get(session['user_id'])

    user_id = session.get('user_id')

    # Se não houver usuário nenhum, cria um guest
    if not user_id:
        guest_username = f"guest_{''.join(random.choices(string.ascii_lowercase + string.digits, k=8))}"
        guest_email = f"{guest_username}@guest.com"
        guest = User(username=guest_username, email=guest_email, role='guest')
        db.session.add(guest)
        db.session.commit()
        session['user_id'] = guest.id
        return guest

    # Caso normal: retorna cliente logado
    return User.query.get(user_id)


# -------------------------------
# Função para proteger rotas admin
# -------------------------------
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Se a chave 'admin' não estiver na sessão, redireciona para login
        if not session.get('is_admin'):
            return redirect(url_for('app_routes.admin_login'))
        return f(*args, **kwargs)
    return decorated_function

# -------------------------------
# Função para proteger rotas de cliente
# -------------------------------
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user = get_current_user()
        # Se não houver usuário ou se for um guest, redireciona para login
        if not user or user.role == 'guest':
            flash("Você precisa estar logado para acessar esta página.", "warning")
            return redirect(url_for('app_routes.login'))
        return f(*args, **kwargs)
    return decorated_function


# -------------------------------
# LOGIN / LOGOUT DO ADMIN
# -------------------------------
@app_routes.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if session.get('is_admin'):
        return redirect(url_for('app_routes.admin_dashboard'))

    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password) and user.role == 'admin':
            session['user_id'] = user.id
            session['is_admin'] = True
            return redirect(url_for('app_routes.admin_dashboard'))
        else:
            flash("Credenciais de admin inválidas.", "error")

    return render_template('admin/admin_login.html')


@app_routes.route('/admin/logout')
def admin_logout():
    session.pop('user_id', None)
    session.pop('is_admin', None)
    flash("Logout de admin realizado com sucesso.", "info")
    return redirect(url_for('app_routes.homepage'))

# -------------------------------
# LOGIN / LOGOUT / REGISTRO DO CLIENTE
# -------------------------------
@app_routes.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = User.query.filter_by(email=email).first() # Removemos o filtro de 'cliente'

        if user and user.check_password(password):
            # Se for admin, redireciona para o dashboard de admin
            if user.role == 'admin':
                session['user_id'] = user.id
                session['is_admin'] = True
                return redirect(url_for('app_routes.admin_dashboard'))
            
            # Se for cliente, faz a lógica de migração do carrinho e redireciona para a home
            elif user.role == 'cliente':
                guest_user = get_current_user()
                if guest_user and guest_user.role == 'guest':
                    for item in guest_user.carrinho_itens:
                        item.user_id = user.id
                    db.session.delete(guest_user)
                    db.session.commit()

                session['user_id'] = user.id
                # flash('Login bem-sucedido!', 'success') # Mensagem removida
                return redirect(url_for('app_routes.homepage'))
        else:
            flash('Email ou senha inválidos.', 'error')
    return render_template('login.html') # Você precisará criar este template

@app_routes.route('/registrar', methods=['GET', 'POST'])
def registrar():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')

        if User.query.filter((User.username == username) | (User.email == email)).first():
            flash('Usuário ou email já existem.', 'error')
        else:
            new_user = User(username=username, email=email, role='cliente')
            new_user.set_password(password)
            db.session.add(new_user)
            db.session.commit()
            flash('Conta criada com sucesso! Faça o login.', 'success')
            return redirect(url_for('app_routes.login'))
    return render_template('registrar.html') # Você precisará criar este template

@app_routes.route('/logout')
def logout():
    """Faz o logout do usuário cliente."""
    session.pop('user_id', None)
    flash('Você saiu da sua conta.', 'info')
    return redirect(url_for('app_routes.login'))

# -------------------------------
# MEUS PEDIDOS (CLIENTE LOGADO)
# -------------------------------
@app_routes.route('/meus-pedidos')
@login_required # Protege a rota, só permite clientes logados
def meus_pedidos():
    user = get_current_user()
    pedidos = Pedido.query.filter_by(comprador_id=user.id)\
                          .options(db.joinedload(Pedido.itens).joinedload(ItemPedido.jogo))\
                          .order_by(Pedido.data_pedido.desc()).all()
    
    return render_template('meus_pedidos.html', 
                           pedidos=pedidos, 
                           show_back_button=True)


# -------------------------------
# HOME DO ADMIN (DASHBOARD) - PROTEGIDA
# -------------------------------
@app_routes.route('/admin/dashboard')
@admin_required # Protege esta rota
def admin_dashboard():
    return render_template('admin/admin_dashboard.html')


# -------------------------------
# ROTA DA HOME DO SITE (PÚBLICA)
# -------------------------------
@app_routes.route('/')
def homepage():
    jogos = Jogo.query.all() # Busca todos os jogos no banco de dados
    return render_template('homepage.html', jogos=jogos, show_back_button=False) # Não mostra o botão de voltar


# -------------------------------
# ROTA DO CARRINHO (PÚBLICA)
# -------------------------------
@app_routes.route('/carrinho')
def carrinho():
    user = get_current_user()
    itens_carrinho = Carrinho.query.filter_by(user_id=user.id).options(db.joinedload(Carrinho.jogo)).all()
    
    subtotal = 0
    for item in itens_carrinho:
        subtotal += item.jogo.preco * item.quantidade
    return render_template('carrinho.html', itens_carrinho=itens_carrinho, subtotal=subtotal, show_back_button=True)


# --- ROTAS DE ADICIONAR/ATUALIZAR/EXCLUIR DO CARRINHO ---
@app_routes.route('/adicionar-carrinho/<int:jogo_id>', methods=['POST'])
def adicionar_ao_carrinho(jogo_id):
    user = get_current_user()
    item = Carrinho.query.filter_by(jogo_id=jogo_id, user_id=user.id).first()
    if item:
        item.quantidade += 1
    else:
        novo_item = Carrinho(jogo_id=jogo_id, quantidade=1, user_id=user.id)
        db.session.add(novo_item)
    db.session.commit()
    return redirect(url_for('app_routes.carrinho'))


@app_routes.route('/atualizar-carrinho/<int:item_id>/<string:acao>')
def atualizar_carrinho(item_id, acao):
    item = Carrinho.query.get(item_id)
    if item:
        if acao == 'aumentar':
            item.quantidade += 1
        elif acao == 'diminuir':
            item.quantidade -= 1
            if item.quantidade < 1:
                db.session.delete(item)
    db.session.commit()
    return redirect(url_for('app_routes.carrinho'))


@app_routes.route('/excluir-item/<int:item_id>')
def excluir_item_carrinho(item_id):
    item = Carrinho.query.get(item_id)
    if item:
        db.session.delete(item)
        db.session.commit()
    return redirect(url_for('app_routes.carrinho'))


# -------------------------------
# CATALOGO (PÚBLICA)
# -------------------------------
@app_routes.route('/jogos/<plataforma_escolhida>')
def catalogo(plataforma_escolhida):
    jogos_filtrados = Jogo.query.filter_by(plataforma=plataforma_escolhida).all()
    plataforma_info = {
        "ps2": "PlayStation 2", "ps3": "PlayStation 3", "ps4": "PlayStation 4",
        "ps5": "PlayStation 5", "xbox360": "Xbox 360", "xboxone": "Xbox One"
    }
    titulo_pagina = f"Jogos de {plataforma_info.get(plataforma_escolhida, plataforma_escolhida)}"
    return render_template('catalogo.html', jogos=jogos_filtrados, titulo_pagina=titulo_pagina, show_back_button=True)


# -------------------------------
# SELEÇÃO DE PAGAMENTO (INTERMEDIÁRIA)
# -------------------------------
@app_routes.route('/selecionar-pagamento', methods=['POST'])
def selecionar_pagamento():
    # Armazena os dados do formulário do carrinho na sessão para uso posterior
    session['pedido_info'] = {
        'tipo_entrega': request.form.get('tipo_entrega'),
        'endereco_entrega': request.form.get('endereco'),
        'nome_comprador': request.form.get('nome_comprador'),
        'telefone_comprador': request.form.get('telefone_comprador'),
        'cpf_comprador': request.form.get('cpf_comprador')
    }

    # Passa a informação se o frete foi selecionado para o template
    show_pagar_na_entrega = (session['pedido_info']['tipo_entrega'] == 'frete')

    return render_template(
        'selecao_pagamento.html',
        show_pagar_na_entrega=show_pagar_na_entrega,
        show_back_button=True
    )

# -------------------------------
# FINALIZAR PEDIDO (PÚBLICA)
# -------------------------------
@app_routes.route('/finalizar-pedido', methods=['POST'])
def finalizar_pedido():
    tipo_entrega = request.form.get('tipo_entrega')
    endereco_entrega = request.form.get('endereco', None)
    nome_comprador = request.form.get('nome_comprador')
    telefone_comprador = request.form.get('telefone_comprador')
    cpf_comprador = request.form.get('cpf_comprador')
    # Pega os dados da sessão e a nova forma de pagamento
    pedido_info = session.get('pedido_info', {})
    forma_pagamento = request.form.get('forma_pagamento')

    valor_frete = 10.0 if pedido_info.get('tipo_entrega') == 'frete' else 0.0

    user = get_current_user()
    itens_carrinho = Carrinho.query.filter_by(user_id=user.id).options(db.joinedload(Carrinho.jogo)).all()
    if not itens_carrinho:
        return redirect(url_for('app_routes.homepage'))

    subtotal = 0
    for item in itens_carrinho:
        subtotal += item.jogo.preco * item.quantidade

    valor_total = subtotal + valor_frete

    novo_pedido = Pedido(
        comprador_id=user.id if user.role != 'guest' else None, # Salva o ID se não for guest
        valor_frete=valor_frete,
        valor_total=valor_total,
        tipo_entrega=pedido_info.get('tipo_entrega'),
        endereco_entrega=pedido_info.get('endereco_entrega'),
        nome_comprador=pedido_info.get('nome_comprador'),
        telefone_comprador=pedido_info.get('telefone_comprador'),
        cpf_comprador=pedido_info.get('cpf_comprador')
    )
    db.session.add(novo_pedido)
    db.session.commit()

    for item_carrinho in itens_carrinho:
        item_pedido = ItemPedido(
            pedido_id=novo_pedido.id,
            jogo_id=item_carrinho.jogo_id,
            quantidade=item_carrinho.quantidade,
            preco_unitario=item_carrinho.jogo.preco
        )
        db.session.add(item_pedido)
        db.session.delete(item_carrinho)

    db.session.commit()
    session.pop('pedido_info', None) # Limpa os dados da sessão

    # Redireciona com base na forma de pagamento
    if forma_pagamento == 'pix':
        return redirect(url_for('app_routes.pagamento_pix', pedido_id=novo_pedido.id))
    else: # Para 'dinheiro' ou 'cartao' (pagamento na entrega)
        return redirect(url_for('app_routes.pedido_confirmado', pedido_id=novo_pedido.id))


# -------------------------------
# PAGAMENTO PIX (PÚBLICA)
# -------------------------------
@app_routes.route('/pagar-pix/<int:pedido_id>')
def pagamento_pix(pedido_id):
    pedido = Pedido.query.get_or_404(pedido_id)
    letras_aleatorias = ''.join(random.choices(string.ascii_uppercase + string.digits, k=25))
    pix_fake = f"000201260014br.gov.bcb.pix0136{letras_aleatorias}5204000053039865802BR5915Junior Games{pedido.id}6009SAOPAULO62070503***6304E7C4"
    return render_template('pagamento_pix.html', pedido=pedido, pix_fake=pix_fake, show_back_button=True)


# -------------------------------
# CONFIRMAÇÃO DE PEDIDO (PÚBLICA)
# -------------------------------
@app_routes.route('/pedido-confirmado/<int:pedido_id>', defaults={'metodo': 'pix'})
@app_routes.route('/pedido-confirmado/<int:pedido_id>/<string:metodo>')
def pedido_confirmado(pedido_id, metodo):
    pedido = Pedido.query.get_or_404(pedido_id)
    return render_template('pedido_confirmado.html', pedido=pedido, metodo=metodo, show_back_button=False)


# -------------------------------
# ADMIN: ADICIONAR JOGO (PROTEGIDA)
# -------------------------------
@app_routes.route('/admin/adicionar', methods=['GET', 'POST'])
@admin_required # Protege esta rota
def admin_adicionar():
    if request.method == 'POST':
        nome = request.form.get('nome')
        plataforma = request.form.get('plataforma')
        preco_str = request.form.get('preco', '0').replace(',', '.')
        try:
            preco = float(preco_str)
        except ValueError:
            preco = 0.0
        descricao = request.form.get('descricao')
        imagem = request.files.get('imagem')

        if imagem and imagem.filename:
            nome_arquivo = secure_filename(imagem.filename)
            caminho = os.path.join(current_app.root_path, 'static', 'imagens', 'jogos', nome_arquivo)
            os.makedirs(os.path.dirname(caminho), exist_ok=True)
            imagem.save(caminho)

            novo_jogo = Jogo(
                nome=nome,
                plataforma=plataforma,
                preco=preco,
                descricao=descricao,
                imagem=nome_arquivo
            )
            db.session.add(novo_jogo)
            db.session.commit()
            # Redireciona para o Dashboard após adicionar
            return redirect(url_for('app_routes.admin_jogos')) 

    return render_template('admin/admin_adicionar.html')


# -------------------------------
# ADMIN: VER PEDIDOS (PROTEGIDA)
# -------------------------------
@app_routes.route('/admin/pedidos')
@admin_required # Protege esta rota
def admin_pedidos():
    pedidos = Pedido.query.options(
        db.joinedload(Pedido.itens).joinedload(ItemPedido.jogo)
    ).order_by(Pedido.data_pedido.desc()).all()
    
    fuso_horario_brasil = timezone(timedelta(hours=-3))
    for pedido in pedidos:
        if pedido.data_pedido:
            data_utc = pedido.data_pedido.replace(tzinfo=timezone.utc)
            pedido.data_pedido_local = data_utc.astimezone(fuso_horario_brasil)
            
    return render_template('admin/admin_pedidos.html', pedidos=pedidos)


# -------------------------------
# ADMIN: MARCAR PEDIDO COMO CONCLUÍDO (PROTEGIDA)
# -------------------------------
@app_routes.route('/admin/pedido/concluir/<int:pedido_id>')
@admin_required # Protege esta rota
def concluir_pedido(pedido_id):
    pedido = Pedido.query.get_or_404(pedido_id)
    pedido.status = 'Concluído'
    db.session.commit()
    return redirect(url_for('app_routes.admin_pedidos'))


# -------------------------------
# ADMIN: GERENCIAR JOGOS (PROTEGIDA)
# -------------------------------
@app_routes.route('/admin/jogos')
@admin_required # Protege esta rota
def admin_jogos():
    jogos = Jogo.query.order_by(Jogo.plataforma, Jogo.nome).all()
    return render_template('admin/admin_jogos.html', jogos=jogos)


# -------------------------------
# ADMIN: EXCLUIR JOGO (PROTEGIDA)
# -------------------------------
@app_routes.route('/admin/jogo/excluir/<int:jogo_id>')
@admin_required # Protege esta rota
def admin_excluir_jogo(jogo_id):
    jogo = Jogo.query.get_or_404(jogo_id)
    db.session.delete(jogo)
    db.session.commit()
    return redirect(url_for('app_routes.admin_jogos'))


# -------------------------------
# ADMIN: EDITAR JOGO (PROTEGIDA)
# -------------------------------
@app_routes.route('/admin/jogo/editar/<int:jogo_id>', methods=['GET', 'POST'])
@admin_required # Protege esta rota
def admin_editar_jogo(jogo_id):
    jogo = Jogo.query.get_or_404(jogo_id)
    if request.method == 'POST':
        jogo.nome = request.form.get('nome')
        jogo.plataforma = request.form.get('plataforma')
        preco_str = request.form.get('preco', '0').replace(',', '.')
        try:
            jogo.preco = float(preco_str)
        except ValueError:
            pass
        jogo.descricao = request.form.get('descricao')
        
        imagem = request.files.get('imagem')
        if imagem and imagem.filename:
            nome_arquivo = secure_filename(imagem.filename)
            caminho = os.path.join(current_app.root_path, 'static', 'imagens', 'jogos', nome_arquivo)
            imagem.save(caminho)
            jogo.imagem = nome_arquivo
            
        db.session.commit()
        return redirect(url_for('app_routes.admin_jogos'))
        
    return render_template('admin/admin_editar_jogo.html', jogo=jogo)