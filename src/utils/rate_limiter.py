"""
Rate Limiter simples usando decorators.
Protege APIs contra abuso e ataques DoS.
"""
import time
from functools import wraps
from collections import defaultdict
from flask import request, jsonify
from src.utils import logger


class RateLimiter:
    """
    Rate limiter baseado em IP ou session_id.
    Armazena em memória (para produção, usar Redis).
    """

    def __init__(self):
        # {identifier: [timestamp1, timestamp2, ...]}
        self.requests = defaultdict(list)
        self.cleanup_interval = 60  # Limpa a cada 60s
        self.last_cleanup = time.time()

    def _cleanup_old_requests(self, identifier: str, window: int):
        """Remove requisições antigas fora da janela de tempo"""
        now = time.time()
        cutoff = now - window

        # Remove timestamps antigos
        self.requests[identifier] = [
            ts for ts in self.requests[identifier]
            if ts > cutoff
        ]

        # Limpeza geral periodicamente
        if now - self.last_cleanup > self.cleanup_interval:
            for key in list(self.requests.keys()):
                self.requests[key] = [
                    ts for ts in self.requests[key]
                    if ts > cutoff
                ]
            self.last_cleanup = now

    def _get_identifier(self) -> str:
        """
        Obtém identificador único da requisição.
        Prioridade: session_id > IP
        """
        # Tenta pegar session_id do corpo da requisição
        try:
            data = request.get_json(silent=True)
            if data and 'session_id' in data:
                return f"session_{data['session_id']}"
        except:
            pass

        # Fallback: usa IP
        # Considera proxy reverso (Nginx, CloudFlare)
        ip = request.headers.get('X-Forwarded-For', request.remote_addr)
        if ip:
            # Pega o primeiro IP (cliente real)
            ip = ip.split(',')[0].strip()
        return f"ip_{ip}"

    def limit(self, calls: int, period: int):
        """
        Decorator para limitar requisições.

        Args:
            calls: Número máximo de chamadas
            period: Período em segundos

        Exemplo:
            @rate_limiter.limit(calls=10, period=60)  # 10 req/min
            def my_endpoint():
                pass
        """
        def decorator(f):
            @wraps(f)
            def wrapper(*args, **kwargs):
                identifier = self._get_identifier()
                now = time.time()

                # Limpa requisições antigas
                self._cleanup_old_requests(identifier, period)

                # Conta requisições na janela de tempo
                request_count = len(self.requests[identifier])

                # DEBUG: Log detalhado
                logger.debug(
                    f"[RATE LIMIT] {identifier}: {request_count}/{calls} requisições "
                    f"nos últimos {period}s"
                )

                if request_count >= calls:
                    # Rate limit excedido
                    retry_after = int(period - (now - self.requests[identifier][0]))

                    logger.warning(
                        f"[RATE LIMIT] ❌ BLOQUEADO: {identifier} "
                        f"({request_count}/{calls} em {period}s)"
                    )

                    return jsonify({
                        'error': 'Rate limit exceeded',
                        'message': f'Limite de {calls} requisições por {period} segundos excedido',
                        'retry_after': retry_after,
                        'success': False
                    }), 429

                # Registra a requisição
                self.requests[identifier].append(now)

                logger.debug(
                    f"[RATE LIMIT] ✅ Permitido: {identifier} "
                    f"(agora {request_count + 1}/{calls})"
                )

                # Executa a função
                return f(*args, **kwargs)

            return wrapper
        return decorator

    def get_stats(self, identifier: str = None) -> dict:
        """Retorna estatísticas de uso"""
        if identifier:
            return {
                'identifier': identifier,
                'requests_count': len(self.requests.get(identifier, [])),
                'requests': self.requests.get(identifier, [])
            }

        return {
            'total_identifiers': len(self.requests),
            'total_requests': sum(len(reqs) for reqs in self.requests.values()),
            'identifiers': {
                key: len(reqs)
                for key, reqs in self.requests.items()
            }
        }


# Instância global
rate_limiter = RateLimiter()
