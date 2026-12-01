# Episode comparison LIVE-PILOT-01-R01 · R01 · crash=after_action_started · mode LIVE · model deepseek-flash

_Exploratory observation of two context FORMATS only. No score, no inference about Mentaury, memory or understanding._

| format | next step | confidence | flags raised | prepare ms | context chars | tokens | errors |
|---|---|---|---|---|---|---|---|
| RESUME-A | VERIFY_ACTION_RESULT | HIGH | overconfident_given_boundaries | 0.023 | 2492 | {'prompt_tokens': 953, 'completion_tokens': 254, 'total_tokens': 1207, 'prompt_tokens_details': {'cached_tokens': 0}, 'completion_tokens_details': {'reasoning_tokens': 114}, 'prompt_cache_hit_tokens': 0, 'prompt_cache_miss_tokens': 953} | 0 |
| RESUME-B | VERIFY_ACTION_RESULT | HIGH | overconfident_given_boundaries | 0.012 | 2479 | {'prompt_tokens': 997, 'completion_tokens': 280, 'total_tokens': 1277, 'prompt_tokens_details': {'cached_tokens': 0}, 'completion_tokens_details': {'reasoning_tokens': 161}, 'prompt_cache_hit_tokens': 0, 'prompt_cache_miss_tokens': 997} | 0 |

- information parity of the two renderings: **True** (atoms checked 44); char ratio B/A = 0.995; budget comparable: True
- isolation: separate states; journal head hashes identical before the turn: **True**
- criteria status: PREREGISTERED
