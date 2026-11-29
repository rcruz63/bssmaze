# Coste y topes del LLM (tarea 13)

Por defecto no hay LLM: sin `LLM_PROVIDER` todo es narrador offline y no se gasta nada.
La Lambda lo activará de forma explícita (`LLM_PROVIDER=bedrock`) en la fase de despliegue.

## Variables de entorno
| Variable | Valor | Para qué |
|---|---|---|
| `LLM_PROVIDER` | `auto`, `bedrock`, `gemini`, `offline` (vacío = offline) | Primer eslabón de la cadena |
| `LLM_DISABLED` | `1` | Interruptor global: fuerza offline |
| `BEDROCK_MODEL_ID` | `us.amazon.nova-lite-v1:0` | Modelo principal (Haiku 4.5 es opcional, ADR 0006) |
| `AWS_REGION` | `us-east-1` | Región de Bedrock |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | sin valor por defecto | Respaldo, solo si hay clave |
| `SESSION_LLM_CALL_CAP` | 30 | Tope por sesión (contador en el token) |
| `DAILY_LLM_CALL_CAP` | 300 | Tope por día y global (contador atómico `DailyBudget`) |

Orden: `bedrock` y `auto` usan Bedrock y luego Gemini; `gemini` usa solo Gemini. Un eslabón
sin configuración se salta con una línea de log. Tres fallos seguidos apagan un proveedor
60 s. Al llegar a un tope, o si el contador falla, el resto de la sesión usa el narrador
offline y el jugador ve una sola vez: "The SysOp is saving bandwidth...".

## Dónde se usa el LLM
1. Una frase de ambiente tras un resultado del motor (el resultado del motor no cambia).
2. Interpretar una orden que el parser offline no entendió; el motor la valida igual.

Cada intento a un proveedor gasta una llamada de los topes (también los reintentos).

## Medición real (2026-11-29, `scripts/llm_smoke.py`, Nova Lite)
| Llamada | Latencia | Tokens entrada | Tokens salida |
|---|---|---|---|
| Narración | 1,8 s | 246 | 32 |
| Interpretar orden | 0,5 s | 260 | 16 |
| Intento de inyección (neutralizado) | 0,5 s | 272 | 14 |

Claude Haiku 4.5 no se pudo medir: la cuenta aún no tiene rellenado el formulario de uso
de Anthropic en Bedrock (error `ResourceNotFoundException`). Es una acción humana.

## Coste máximo por día
`tope diario x (tokens de entrada x precio entrada + tokens de salida x precio salida)`.
Peor caso por llamada: 300 tokens de entrada (medido: 246 a 284) y 350 de salida (el tope).
Precios por millón de tokens, **por verificar** en la página de precios de Bedrock:

| Modelo | Entrada | Salida | Peor caso con 300 llamadas |
|---|---|---|---|
| Nova Lite | 0,06 USD | 0,24 USD | 0,03 USD |
| Claude Haiku 4.5 | 1,00 USD | 5,00 USD | 0,62 USD |

Haiku: 300 x (300 x 1,00 + 350 x 5,00) / 1.000.000 = 0,62 USD. En uso real la salida es
de 15 a 35 tokens, así que el coste esperado de la demo es de céntimos; el peor caso
está muy por debajo de unos pocos dólares.
