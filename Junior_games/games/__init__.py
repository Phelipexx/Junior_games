from flask import Flask, session
from flask_cors import CORS
from .extensions import db     # <-- O PONTO É VITAL
from .routes import app_routes # <-- O PONTO É VITAL

app = Flask(__name__)  # <-- 'app' é definido AQUI
CORS(app)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///junior_games.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.secret_key = "uma_chave_secreta_long_e_segura"


db.init_app(app)

app.register_blueprint(app_routes)

@app.cli.command("clean-guests")
def clean_guests():
    """Remove usuários guest com mais de 24 horas."""
    from datetime import datetime, timedelta
    from .models import User
    
    limite = datetime.utcnow() - timedelta(hours=24)
    guests_antigos = User.query.filter(User.role == 'guest', User.created_at < limite).all()
    
    if not guests_antigos:
        print("Nenhum usuário guest antigo para limpar.")
        return
        
    for guest in guests_antigos:
        db.session.delete(guest)
        
    db.session.commit()
    print(f"{len(guests_antigos)} usuários guest foram removidos.")

@app.cli.command("seed")
def seed_db():
    """Popula o banco de dados com dados iniciais para teste."""
    from .models import Jogo, User

    # Verifica se já existem jogos para não duplicar
    if Jogo.query.first():
        print("O banco de dados já possui dados. Abortando o seed.")
        return

    print("Populando o banco de dados com jogos de exemplo...")

    # --- Criação de Jogos ---
    # Lista completa com base em todas as imagens na pasta /jogos/
    jogos_iniciais = [
        Jogo(nome="Battlefield 6", plataforma="ps5", preco=250.00, descricao="Lute em campos de batalha futuristas com guerra em grande escala.", imagem="Battlefield_6.jpg"),
        Jogo(nome="Call of Duty: Black Ops II", plataforma="ps3", preco=89.90, descricao="Um conflito entre passado e futuro com ação intensa.", imagem="Call_of_Duty.jpg"),
        Jogo(nome="Crash Bandicoot", plataforma="ps3", preco=79.90, descricao="Aventura clássica de plataforma com o marsupial mais famoso dos games.", imagem="Crash_PS3.jpg"),
        Jogo(nome="Counter-Strike 2", plataforma="ps5", preco=150.00, descricao="A evolução do FPS tático mais popular do mundo.", imagem="CS2.jpg"),
        Jogo(nome="Deadpool", plataforma="xbox360", preco=99.00, descricao="Ação e comédia com o mercenário tagarela da Marvel.", imagem="DEaDpool.jpg"),
        Jogo(nome="Forza Horizon", plataforma="xbox360", preco=119.90, descricao="Explore o Colorado em um festival de carros e música.", imagem="forza5.jpg"),
        Jogo(nome="God of War II", plataforma="ps2", preco=49.90, descricao="A jornada de vingança de Kratos contra os deuses do Olimpo.", imagem="god_of_war.png"),
        Jogo(nome="Gran Turismo 7", plataforma="ps5", preco=299.90, descricao="O simulador de corrida definitivo com realismo impressionante.", imagem="Gran_Turismo_7_PS5.jpg"),
        Jogo(nome="GTA: San Andreas", plataforma="ps2", preco=59.90, descricao="Explore o estado de San Andreas e construa seu império do crime.", imagem="Grand_Theft_Auto_San_Andreas.png"),
        Jogo(nome="It Takes Two", plataforma="ps4", preco=199.00, descricao="Embarque na jornada mais maluca da sua vida em It Takes Two.", imagem="ittakestwo.jpg"),
        Jogo(nome="Minecraft", plataforma="ps4", preco=120.00, descricao="Construa, explore e sobreviva em um mundo feito de blocos.", imagem="Minecraft_PS4.jpg"),
        Jogo(nome="Red Dead Redemption 2", plataforma="xboxone", preco=149.99, descricao="Uma história épica de honra e lealdade no final da era do Velho Oeste.", imagem="RED_dead_2.jpg"),
        Jogo(nome="Ultimate Spider-Man", plataforma="ps2", preco=69.90, descricao="Jogue como Spider-Man e Venom nesta clássica aventura.", imagem="Spider_man.jpg")
    ]
    db.session.add_all(jogos_iniciais)

    # --- Criação de Usuários ---
    print("Criando usuário admin e cliente de teste...")

    # Admin
    if not User.query.filter_by(email='admin@admin.com').first():
        admin = User(username='admin', email='admin@admin.com', role='admin')
        admin.set_password('1234') # Lembre-se de usar uma senha forte em produção
        db.session.add(admin)

    # Cliente de teste
    if not User.query.filter_by(email='cliente@teste.com').first():
        cliente = User(username='cliente_teste', email='cliente@teste.com', role='cliente')
        cliente.set_password('senha123')
        db.session.add(cliente)

    try:
        db.session.commit()
        print("Banco de dados populado com sucesso!")
    except Exception as e:
        db.session.rollback()
        print(f"Erro ao popular o banco de dados: {e}")

@app.context_processor
def inject_user():
    """Retorna o usuário correto para os templates (admin, cliente ou guest)."""
    from .models import User

    # Admin logado
    if session.get('is_admin') and session.get('user_id'):
        user = User.query.get(session['user_id'])
        return dict(current_user=user)

    user_id = session.get('user_id')
    if user_id:
        user = User.query.get(user_id)
        return dict(current_user=user)

    return dict(current_user=None)
