from .extensions import db 
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

class Jogo(db.Model):
# ... (código existente) ...
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    plataforma = db.Column(db.String(50), nullable=False)
# ... (código existente) ...
    preco = db.Column(db.Float, nullable=False)
    descricao = db.Column(db.Text, nullable=False) 
    imagem = db.Column(db.String(200), nullable=True)
# ... (código existente) ...
    
    itens_pedido = db.relationship('ItemPedido', back_populates='jogo', lazy=True)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256))
    # Papéis: 'cliente', 'admin', 'guest'
    role = db.Column(db.String(20), nullable=False, default='cliente')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relacionamento com o carrinho
    carrinho_itens = db.relationship('Carrinho', back_populates='user', lazy=True, cascade="all, delete-orphan")
    pedidos = db.relationship('Pedido', back_populates='comprador', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Carrinho(db.Model):
# ... (código existente) ...
    id = db.Column(db.Integer, primary_key=True)
    jogo_id = db.Column(db.Integer, db.ForeignKey('jogo.id'))
    quantidade = db.Column(db.Integer, default=1)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    
    jogo = db.relationship('Jogo')
    user = db.relationship('User', back_populates='carrinho_itens')

# --- MODELO DE PEDIDO ATUALIZADO ---
class Pedido(db.Model):
# ... (código existente) ...
    id = db.Column(db.Integer, primary_key=True)
    valor_frete = db.Column(db.Float, nullable=False)
    valor_total = db.Column(db.Float, nullable=False)
# ... (código existente) ...
    tipo_entrega = db.Column(db.String(50), nullable=False) 
    endereco_entrega = db.Column(db.Text, nullable=True) 
    
    nome_comprador = db.Column(db.String(100), nullable=False)
# ... (código existente) ...
    telefone_comprador = db.Column(db.String(20), nullable=False)
    cpf_comprador = db.Column(db.String(20), nullable=False) 
    
    # --- [NOVO] VÍNCULO COM O USUÁRIO ---
    comprador_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True) # Nullable para manter compatibilidade se necessário

    # --- [NOVO] CAMPO DE STATUS ---
    status = db.Column(db.String(50), nullable=False, default='Pendente') # Pendente, Concluído
    # --- FIM DO NOVO CAMPO ---
    
    data_pedido = db.Column(db.DateTime, server_default=db.func.now())
# ... (código existente) ...
    
    itens = db.relationship('ItemPedido', back_populates='pedido', lazy=True, cascade="all, delete-orphan")
    comprador = db.relationship('User', back_populates='pedidos')

# --- MODELO DE ITENS DO PEDIDO ---
class ItemPedido(db.Model):
# ... (código existente) ...
    id = db.Column(db.Integer, primary_key=True)
    pedido_id = db.Column(db.Integer, db.ForeignKey('pedido.id'), nullable=False)
    jogo_id = db.Column(db.Integer, db.ForeignKey('jogo.id'), nullable=False)
# ... (código existente) ...
    quantidade = db.Column(db.Integer, nullable=False)
    preco_unitario = db.Column(db.Float, nullable=False) 
    
# ... (código existente) ...
    pedido = db.relationship('Pedido', back_populates='itens')
    jogo = db.relationship('Jogo', back_populates='itens_pedido')
