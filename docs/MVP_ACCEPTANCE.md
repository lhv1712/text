# MVP Acceptance

Maps `plan.txt` Section O acceptance tests to automated tests / manual steps.

| # | Acceptance test | Automated | Manual |
|---|---|---|---|
| 1 | Create character, attributes, skills | `test_mvp.py::test_mvp_character_creation` | Character panel shows stats/attrs/skills |
| 2 | Move, time, discovery | `test_mvp.py::test_mvp_travel_and_clock` | Map click travels; clock updates |
| 3 | AI returns valid result | `test_ai.py`, `test_offline.py` | Chat replies |
| 4 | NPC remembers event | `test_npc.py::test_perception_records_co_present_event` | Talk to NPC after event |
| 5 | AI cannot create non-existent item | `test_mvp.py::test_mvp_item_registry`, `test_economy.py` | Generate quest; no phantom items |
| 6 | Combat, damage, morale | `test_mvp.py::test_mvp_combat`, `test_military.py` | Army battle; HP/morale change |
| 7 | Trade, no negative money | `test_mvp.py::test_mvp_trade_no_negative_gold`, `test_economy.py` | Buy/sell; gold never < 0 |
| 8 | Quest, reward | `test_mvp.py::test_mvp_quest_reward_once`, `test_quests.py` | Accept/progress/complete; reward once |
| 9 | Faction, relations | `test_mvp.py::test_mvp_faction_relations`, `test_factions.py` | War/peace/alliance |
| 10 | World simulation 30 days | `test_mvp.py::test_mvp_30_day_simulation` | Run 30 ticks; no errors |
| 11 | Save/load | `test_save_load.py` | Save, mutate, load |
| 12 | Offline | `test_offline.py` | No model/network; playable |
| 13 | 1920x1080 | `test_performance.py::test_layout_targets_1920x1080` | Open at 1920x1080; panels fit |

## Definition of done
- `pytest` all green; `npm run build` succeeds.
- `scripts/run.ps1` serves app at `http://127.0.0.1:8000/`.
- Offline flow works with MockRuntime.