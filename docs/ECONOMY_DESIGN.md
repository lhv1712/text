# Economy & Inventory Design (Phase 10)

## Overview
Code-authoritative economy: item catalog, inventory, equipment, market trading, food, property, businesses, tax, treasury. All value changes transactional and validated (RULE-03/04/05/06). No AI.

## Data model
### items
- `name` (unique), `item_type` (weapon/armor/food/material/consumable/misc), `base_price`, `weight`, `is_equipment`, `effects` (JSON), `description`

### player_inventory (extended)
- `player_id`, `item_id` (FK items.id, nullable), `item_name`, `quantity`, `item_type`, `is_equipped`

### properties
- `player_id`, `location_id`, `property_type` (house/land/shop), `purchase_price`, `created_day`

### businesses
- `player_id`, `location_id`, `business_type` (shop/inn/farm), `level`, `income_per_day`, `tax_rate`, `created_day`

### player_treasury
- `player_id` (unique), `balance`, `last_accrued_day`

### reused
- `player_profiles.gold` carried currency, `locations`

## Market pricing
- `price = base_price * location_modifier(location) * day_factor(item_id, world_day)`
- `day_factor` deterministic in [0.85, 1.15] from (item_id, world_day)
- buy at price; sell at `int(price * 0.6)`

## Rules
- Buy: reject if gold < price*count; deduct gold; add item.
- Sell: reject if not owned; remove item; add gold.
- Equip: only is_equipment items; toggles is_equipped.
- Consume: food/consumable only; apply effects (hp/stamina/morale) capped; decrement.
- Property: buy by type price; sell refunds 50%.
- Business: buy by type; upgrade cost = base*level, income increases; sell refunds 50%*level.
- Treasury: deposit gold->treasury; withdraw treasury->gold; both reject if insufficient.
- Accrual: `accrue_economy(player_id, current_day)` pays business income for elapsed days
  into treasury minus tax (tax_rate%); idempotent via last_accrued_day.

## API (`/economy`)
- POST/GET /items
- GET/POST /inventory; POST /inventory/{id}/equip | /unequip | /consume
- GET /market; POST /buy | /sell
- POST/GET /properties; POST /properties/{id}/sell
- POST/GET /businesses; POST /businesses/{id}/upgrade | /sell
- GET /treasury; POST /treasury/deposit | /withdraw
- POST /accrue

## Constants
`backend/systems/economy.py`: SELL_RATIO, DEFAULT_TAX_RATE, PROPERTY_PRICES, BUSINESS_PRICES,
BUSINESS_INCOME, PROPERTY/BUSINESS refund ratios, VALID_ITEM_TYPES.