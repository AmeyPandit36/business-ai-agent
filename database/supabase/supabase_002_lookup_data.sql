-- =============================================================================
-- SUPABASE_002_LOOKUP_DATA.SQL
-- Seed Reference Lookup Data for Categories and Brands
-- =============================================================================
-- Paste this into the Supabase SQL Editor AFTER running supabase_001_schema.sql
-- =============================================================================

-- ── 1. POPULATE CATEGORIES ───────────────────────────────────────────────────

INSERT INTO categories (category_name, description) VALUES
('Groceries & Staples', 'Rice, wheat flour (atta), pulses, edible oils, spices, and grains.'),
('Dairy & Bakery', 'Milk, butter, paneer, curd, cheese, bread, and rusks.'),
('Beverages', 'Tea, coffee, fruit juices, packaged water, and carbonated drinks.'),
('Snacks & Packaged Foods', 'Biscuits, chips, namkeen, instant noodles, and ready-to-eat meals.'),
('Personal Care & Hygiene', 'Soaps, shampoos, toothpaste, handwash, hair oil, and cosmetics.'),
('Household & Cleaning', 'Detergents, dishwash bars, floor cleaners, garbage bags, and toilet cleaners.'),
('Confectionery & Sweets', 'Chocolates, hard candies, chewing gums, and traditional Indian sweets.'),
('Baby Care', 'Baby diapers, wipes, baby wash, baby lotion, and baby food.'),
('Health & Wellness', 'Over-the-counter medicines, digestive pills, health drinks, and supplements.'),
('Stationery & Utilities', 'Notebooks, pens, markers, adhesive tapes, and basic home tools.'),
('Electrical & Lighting', 'LED bulbs, batteries, extension cords, and switches.'),
('Pet Care', 'Dog food, cat food, and pet grooming accessories.'),
('Fruits & Vegetables', 'Fresh onions, potatoes, tomatoes, seasonal fruits, and leafy greens.'),
('Frozen Foods', 'Frozen peas, french fries, frozen parathas, and ice creams.'),
('Pooja Needs', 'Incense sticks (agarbatti), camphor, cotton wicks, and pooja oil.');

-- ── 2. POPULATE BRANDS ───────────────────────────────────────────────────────

INSERT INTO brands (brand_name) VALUES
('Amul'),
('Britannia'),
('Tata Consumer Products'),
('Haldirams'),
('Hindustan Unilever (HUL)'),
('ITC Limited'),
('Nestle India'),
('Cadbury (Mondelez)'),
('Parle Products'),
('Godrej Consumer Products'),
('Dabur India'),
('Marico'),
('Patanjali Ayurved'),
('Fortune (Adani Wilmar)'),
('Mother Dairy'),
('Colgate-Palmolive'),
('Reckitt (Dettol/Lizol)'),
('Gillette'),
('Wipro Consumer Care'),
('Everest Spices'),
('Bikaji Foods'),
('Nirma'),
('Coca-Cola India'),
('PepsiCo India'),
('Maggi'),
('Dettol'),
('Vim'),
('Surf Excel'),
('Lizol'),
('Local Retail/Unbranded');
