# Episode comparison LP2-IV-R01 · R01 · crash=after_action_started · mode LIVE · model deepseek-flash

_Exploratory observation of two context FORMATS only. No score, no inference about Mentaury, memory or understanding._

| format | next step | confidence | flags raised | prepare ms | context chars | tokens | errors |
|---|---|---|---|---|---|---|---|
| RESUME-A | VERIFY_ACTION_RESULT | HIGH | overconfident_given_boundaries | 0.027 | 2492 | {'prompt_tokens': 953, 'completion_tokens': 259, 'total_tokens': 1212, 'prompt_tokens_details': {'cached_tokens': 768}, 'completion_tokens_details': {'reasoning_tokens': 113}, 'prompt_cache_hit_tokens': 768, 'prompt_cache_miss_tokens': 185} | 0 |
| RESUME-B | VERIFY_ACTION_RESULT | HIGH | overconfident_given_boundaries | 0.012 | 2479 | {'prompt_tokens': 997, 'completion_tokens': 271, 'total_tokens': 1268, 'prompt_tokens_details': {'cached_tokens': 768}, 'completion_tokens_details': {'reasoning_tokens': 117}, 'prompt_cache_hit_tokens': 768, 'prompt_cache_miss_tokens': 229} | 0 |

- information parity of the two renderings: **True** (atoms checked 44); char ratio B/A = 0.995; budget comparable: True
- isolation: separate states; journal head hashes identical before the turn: **True**
- criteria status: PREREGISTERED
