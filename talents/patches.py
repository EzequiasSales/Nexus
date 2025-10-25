"""
Patches utilitarios aplicados na inicializacao da aplicacao.

Atualmente o objetivo principal e contornar incompatibilidades do modulo
``copy`` do Python com o Django Admin (especialmente em ambientes onde o
``copy.py`` padrao nao esta disponivel ou foi substituido). O Django espera que
``copy.copy(super())`` funcione dentro de ``BaseContext.__copy__``; quando isso
falha, o Admin dispara erros ao renderizar paginas como /admin/auth/user/.

Aqui reimplementamos ``BaseContext.__copy__`` de forma direta, sem depender do
``copy`` global, garantindo um clone shallow dos atributos relevantes.
"""

from django.template.context import BaseContext


def _basecontext_copy(self):
    """
    Replica o comportamento de ``BaseContext.__copy__`` sem depender de
    ``copy.copy(super())``. Funciona inclusive para subclasses que exigem
    parametros em __init__ (ex.: RequestContext) ao criar o clone via
    ``object.__new__`` e reaproveitar o __dict__ existente.
    """

    duplicate = object.__new__(self.__class__)
    duplicate.__dict__.update(self.__dict__)
    # garante lista nova, mantendo referencias internas identicas ao original
    duplicate.dicts = self.dicts[:]
    return duplicate


# Aplica o patch apenas uma vez na inicializacao da app.
if getattr(BaseContext.__copy__, "__patched__", False) is False:
    BaseContext.__copy__ = _basecontext_copy
    BaseContext.__copy__.__patched__ = True
