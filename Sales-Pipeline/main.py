#Start by importing Python's in built CSV Reader
import csv

#Open our sales.csv file
with open("sales.csv", "r", newline="", encoding="utf-8") as file:

    #Using the header names as dictionary keys
    reader = csv.DictReader(file)

    total_sales = 0
    order_count = 0
    sales_by_product = {}
    sales_by_date = {}



    #Read and display one sales record at a time
    for sale in reader:
        
        #Get teh product name
        product = sale["product"]

        order_date = sale["order_date"]

        #Get the price and quantity
        price = int(sale["unit_price"])
        quantity = int(sale["quantity"])

        #calculate the total order amount for each product
        order_amount = quantity * price

        if order_date not in sales_by_date:
            sales_by_date[order_date] = 
        sales_by_date[order_date] += 

        if product not in sales_by_product:
            sales_by_product[product] = 0

        sales_by_product[product] += order_amount

        #calculate the total sales
        total_sales += order_amount
        order_count += 1

        
        if order_amount >= 200:
            print(f"Large order: {product} - KSH {order_amount}")
        else:
            print(f"{product}: KSH {order_amount}")
        


        
        

    print(f"Total sales: Ksh {total_sales}")
    print(f"Number of orders: {order_count}")
    if order_count > 0:
        print(f"Average order amount: KSh {total_sales / order_count:.2f}")
    else:
        print("No orders found. Average amount is unavailable.")

    print("\nSales by product:")

    for product_name, amount in sales_by_product.items():
        print(f"{product_name}: Ksh{amount}")

    print("\nSales by date:")

    for order_date, amount in sales_by_date.items():
        print(f"{order_date}: KSh {amount}")
        