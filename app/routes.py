"""Rotas da API REST do Estoque Fácil."""

import os

from flask import Blueprint, jsonify, request

from .models import (
    atualizar_quantidade,
    buscar_produto,
    criar_produto,
    deletar_produto,
    listar_produtos,
    produtos_estoque_baixo,
    valor_total_estoque,
)

bp = Blueprint("api", __name__)


@bp.get("/health")
def health():
    return jsonify(status="ok", version=os.environ.get("APP_VERSION", "dev"))


@bp.get("/produtos")
def rota_listar():
    return jsonify(listar_produtos())


@bp.post("/produtos")
def rota_criar():
    dados = request.get_json(silent=True) or {}
    nome = str(dados.get("nome", "")).strip()
    if not nome:
        return jsonify(erro="O campo 'nome' é obrigatório."), 400
    try:
        quantidade = int(dados.get("quantidade", 0))
        preco = float(dados.get("preco", 0))
        minimo = int(dados.get("estoque_minimo", 5))
    except (TypeError, ValueError):
        return jsonify(
            erro="quantidade, preco e estoque_minimo devem ser numéricos."
        ), 400
    if quantidade < 0 or preco < 0 or minimo < 0:
        return jsonify(erro="Valores não podem ser negativos."), 400
    return jsonify(criar_produto(nome, quantidade, preco, minimo)), 201


@bp.get("/produtos/<int:produto_id>")
def rota_buscar(produto_id: int):
    produto = buscar_produto(produto_id)
    if produto is None:
        return jsonify(erro="Produto não encontrado."), 404
    return jsonify(produto)


@bp.put("/produtos/<int:produto_id>")
def rota_atualizar(produto_id: int):
    dados = request.get_json(silent=True) or {}
    try:
        quantidade = int(dados["quantidade"])
    except (KeyError, TypeError, ValueError):
        return jsonify(erro="Informe 'quantidade' como número inteiro."), 400
    if quantidade < 0:
        return jsonify(erro="A quantidade não pode ser negativa."), 400
    if buscar_produto(produto_id) is None:
        return jsonify(erro="Produto não encontrado."), 404
    return jsonify(atualizar_quantidade(produto_id, quantidade))


@bp.delete("/produtos/<int:produto_id>")
def rota_deletar(produto_id: int):
    if buscar_produto(produto_id) is None:
        return jsonify(erro="Produto não encontrado."), 404
    deletar_produto(produto_id)
    return "", 204


@bp.get("/alertas/estoque-baixo")
def rota_estoque_baixo():
    return jsonify(produtos_estoque_baixo())


@bp.get("/relatorio/valor-total")
def rota_valor_total():
    return jsonify(valor_total=round(valor_total_estoque(), 2))
