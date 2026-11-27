import pandas as pd

data = {
    "Order ID": [5001, 5002, 5003, 5004, 5005],
    "Customer Name": ["Aarav Sharma", "Diya Nair", "Rohan Verma", "Sneha Rao", "Vikram Menon"],
    "Product": ["Mechanical Keyboard", "Wireless Mouse", "27-inch Monitor", "USB-C Dock", "Laptop Stand"],
    "Quantity": [2, 5, 1, 3, 4],
    "Total Amount": [4999.00, 3995.00, 18500.00, 7497.00, 3196.00]
}

df = pd.DataFrame(data)
df.to_excel("orders_sample.xlsx", index=False)
print("Created orders_sample.xlsx successfully!")
