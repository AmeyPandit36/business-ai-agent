import csv
import random
from datetime import datetime, timedelta

# List of typical retail grocery products, prices, and costs
PRODUCTS = [
    ("Amul Butter 500g", 275.00, 240.00, "Amul Distributor"),
    ("Britannia Marie Gold 250g", 30.00, 25.00, "Britannia Logistics"),
    ("Tata Salt 1kg", 28.00, 22.00, "Tata Consumer Dist"),
    ("Maggi 2-Min Noodles 70g", 14.00, 11.50, "Nestle Warehouse"),
    ("Surf Excel Easy Wash 1kg", 140.00, 110.00, "HUL Depot"),
    ("Everest Garam Masala 100g", 85.00, 72.00, "Everest Spices"),
    ("Cadbury Dairy Milk 50g", 100.00, 80.00, "Cadbury Mondelez"),
    ("Britannia Good Day 150g", 40.00, 34.00, "Britannia Logistics"),
    ("Amul Taaza Milk 1L", 66.00, 58.00, "Amul Distributor"),
    ("Tata Tea Premium 250g", 150.00, 128.00, "Tata Consumer Dist"),
    ("Coca-Cola 1.25L", 65.00, 50.00, "Coca-Cola Bottling"),
    ("Haldiram Bhujia 150g", 50.00, 42.00, "Haldiram Foods"),
    ("Aashirvaad Shudh Chakki Atta 5kg", 260.00, 225.00, "ITC Depot"),
    ("Fortune Soya Health Oil 1L", 165.00, 142.00, "Adani Wilmar"),
    ("Dettol Liquid Handwash 200ml", 99.00, 82.00, "Reckitt Warehouse"),
]

CUSTOMERS = [
    "Amey Pandit", "Alice Smith", "Bob Jones", "Charlie Brown", "Dave Wilson",
    "Elena Rostova", "Fiona Gallagher", "George Costanza", "Hannah Abbott", "Ian Malcolm",
    "John Doe", "Jane Doe", "Kevin Malone", "Lisa Simpson", "Michael Scott"
]

def generate_csv(filename="mock_sales_1000.csv", num_rows=1000):
    start_date = datetime.now() - timedelta(days=45)
    
    # Pre-generate some invoice IDs so same invoice has multiple items
    invoice_ids = [f"INV-{10000 + i}" for i in range(1, 800)]
    
    # Pre-generate invoice metadata to ensure duplicate invoices have identical customers/dates (no anomalies)
    invoice_metadata = {}
    for inv in invoice_ids:
        invoice_metadata[inv] = {
            "customer": random.choice(CUSTOMERS),
            "date": (start_date + timedelta(days=random.randint(0, 44))).strftime("%Y-%m-%d")
        }

    with open(filename, mode="w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["invoice", "product", "date", "price", "quantity", "amount", "gst", "cost", "stock", "customer", "supplier"])
        
        for _ in range(num_rows):
            inv = random.choice(invoice_ids)
            meta = invoice_metadata[inv]
            
            prod_name, price, cost, supplier = random.choice(PRODUCTS)
            
            qty = random.randint(1, 10)
            amount = price * qty
            # Standard GST rate of 18%
            gst = round(amount * 0.18, 2)
            
            stock = random.randint(10, 500)
            
            writer.writerow([
                inv,
                prod_name,
                meta["date"],
                price,
                qty,
                amount,
                gst,
                cost,
                stock,
                meta["customer"],
                supplier
            ])

if __name__ == "__main__":
    generate_csv()
    print("Generated mock_sales_1000.csv successfully with 1000 rows!")
