#Start by importing Python's in built CSV Reader
import csv

def calculate_order_amount(quantity, unit_price):
    return quantity * unit_price

def clasify_order(amount, threshold=300):
    if amount >= threshold:
        return "Large order."
    return "Standard order."

def calculate_average(total, count):
    if count == 0:
        return None

    return total / count

#Open our sales.csv file
with open("sales.csv", "r", newline="", encoding="utf-8") as file:

    #Using the header names as dictionary keys
    reader = csv.DictReader(file)

    total_sales = 0
    order_count = 0
    sales_by_product = {}
    sales_by_date = {}
    units_by_product = {}



    #Read and display one sales record at a time
    for sale in reader:
        
        #Get teh product name
        product = sale["product"].strip().lower()

        order_date = sale["order_date"]

        #Get the price and quantity
        price = int(sale["unit_price"])
        quantity = int(sale["quantity"])

        if product not in units_by_product:
            units_by_product[product] = 0
        units_by_product[product] += quantity

        #calculate the total order amount for each product
        order_amount = calculate_order_amount(quantity, price)

        if order_date not in sales_by_date:
            sales_by_date[order_date] = 0
        sales_by_date[order_date] += order_amount

        if product not in sales_by_product:
            sales_by_product[product] = 0

        sales_by_product[product] += order_amount

        #calculate the total sales
        total_sales += order_amount
        order_count += 1

        
        label = clasify_order(order_amount)

        print(f"{label}: {product} - Ksh {order_amount}")
            
        
    summary = {
        "total_sales": total_sales,
        "order_count": order_count,
        "average_order_amount": calculate_average(total_sales, order_count),
        "sales_by_product": sales_by_product,
        "units_by_product": units_by_product,
        "sales_by_date": sales_by_date,
    }       
        


    average = calculate_order_amount(total_sales, order_count)  
        

    print(f"Total sales: Ksh {summary['total_sales']}")
    print(f"Number of orders: {summary['order_count']}")
    if average is None:
        print("No orders found.")
    else:
        print(f"Average order amount: Ksh {average:.2f}")

    print("\nSales by product:")

    for product_name, amount in sales_by_product.items():
        print(f"{product_name}: Ksh{amount}")

    print("\nSales by date:")

    for order_date, amount in sales_by_date.items():
        print(f"{order_date}: KSh {amount}")

    print("\nProduct Sales Summary:")

    for product, units in units_by_product.items():
        amount = sales_by_product[product]
        
        print(f"{product}: {units} {product}s sold for a total of Ksh{amount}")

        


