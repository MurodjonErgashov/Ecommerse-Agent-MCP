"""The eval set, written as (category, question, gold SQL). Run to rebuild questions.yml.

Wording matters: each question says exactly which columns and filters it wants, so a
wrong answer means the agent was wrong, not that the question was vague.
Add "ordered" only where the order of rows is part of the answer.
"""
from pathlib import Path

import yaml

R = "order_status not in ('canceled','unavailable')"  # the revenue filter
ITEMS = "fct_order_items i join fct_orders o using(order_id)"
PROD = ITEMS + " join dim_products p using(product_id)"
SELL = ITEMS + " join dim_sellers s using(seller_id)"
CUST = "fct_orders o join dim_customers c using(customer_id)"

Q: list[tuple] = []


def q(category, question, sql, ordered=False):
    Q.append((category, question, sql, ordered))


# --- counts
q("basic", "How many orders are there in total?", "select count(*) from fct_orders")
q("basic", "How many orders have status delivered?", "select count(*) from fct_orders where order_status='delivered'")
q("basic", "How many orders were canceled (status 'canceled')?", "select count(*) from fct_orders where order_status='canceled'")
q("basic", "How many sellers are there?", "select count(*) from dim_sellers")
q("basic", "How many products are in the product table?", "select count(*) from dim_products")
q("basic", "How many unique customers (people) are there?", "select count(distinct customer_key) from dim_customers")
q("basic", "How many order items were sold in total, all order statuses?", "select count(*) from fct_order_items")
q("basic", "How many orders were placed in 2017?", "select count(*) from fct_orders where year(purchase_date)=2017")
q("basic", "How many orders were placed in March 2018?", "select count(*) from fct_orders where purchase_date between '2018-03-01' and '2018-03-31'")
q("basic", "How many orders have no items at all?", "select count(*) from fct_orders where item_count=0")
q("basic", "How many distinct product categories exist in the product table, counting 'unknown' as one?", "select count(distinct category) from dim_products")
q("basic", "How many orders were placed on 2017-11-24?", "select count(*) from fct_orders where purchase_date='2017-11-24'")
# --- revenue
q("revenue", "What is total revenue across all time, rounded to 2 decimals?", f"select round(sum(items_value),2) from fct_orders where {R}")
for year in (2017, 2018):
    q("revenue", f"What was revenue in {year}, rounded to 2 decimals?", f"select round(sum(items_value),2) from fct_orders where {R} and year(purchase_date)={year}")
q("revenue", "What is the total freight value over revenue orders (not canceled or unavailable), rounded to 2 decimals?", f"select round(sum(freight_value),2) from fct_orders where {R}")
q("revenue", "What is the average order value, rounded to 2 decimals?", f"select round(sum(items_value)/count(*),2) from fct_orders where {R} and item_count>0")
q("revenue", "What was the average order value in 2018, rounded to 2 decimals?", f"select round(sum(items_value)/count(*),2) from fct_orders where {R} and item_count>0 and year(purchase_date)=2018")
q("revenue", "Show revenue per year as two columns: year and revenue (2 decimals).", f"select year(purchase_date), round(sum(items_value),2) from fct_orders where {R} group by 1 order by 1")
q("revenue", "Monthly revenue for 2017: month as YYYY-MM and revenue (2 decimals), in month order.", f"select strftime(purchase_date,'%Y-%m'), round(sum(items_value),2) from fct_orders where {R} and year(purchase_date)=2017 group by 1 order by 1", True)
q("revenue", "Which month (YYYY-MM) had the highest revenue? Give the month and the revenue (2 decimals).", f"select strftime(purchase_date,'%Y-%m'), round(sum(items_value),2) r from fct_orders where {R} group by 1 order by r desc limit 1")
q("revenue", "What share of revenue (percentage 0-100, 2 decimals) came from orders placed in 2018?", f"select round(100.0*sum(items_value) filter (where year(purchase_date)=2018)/sum(items_value),2) from fct_orders where {R}")
q("revenue", "What is the highest single order value by items value, over all statuses?", "select max(items_value) from fct_orders")
q("revenue", "What is the average price of an order item over all items, rounded to 2 decimals?", "select round(avg(price),2) from fct_order_items")
q("revenue", "Revenue in Q4 2017 (October to December), rounded to 2 decimals?", f"select round(sum(items_value),2) from fct_orders where {R} and purchase_date between '2017-10-01' and '2017-12-31'")
# --- categories and products
for n in (5, 10):
    q("category", f"Top {n} product categories by revenue: category and revenue (2 decimals), highest first.", f"select p.category, round(sum(i.price),2) r from {PROD} where o.{R} group by 1 order by r desc limit {n}", True)
q("category", "Top 5 product categories by number of items sold on revenue orders: category and item count, highest first.", f"select p.category, count(*) n from {PROD} where o.{R} group by 1 order by n desc limit 5", True)
for cat in ("health_beauty", "watches_gifts", "toys", "furniture_decor"):
    q("category", f"What is the revenue of the category {cat}, rounded to 2 decimals?", f"select round(sum(i.price),2) from {PROD} where o.{R} and p.category='{cat}'")
q("category", "How many distinct orders (any status) contain at least one item from the category computers_accessories?", f"select count(distinct i.order_id) from {PROD} where p.category='computers_accessories'")
q("category", "How many products are in the category perfumery?", "select count(*) from dim_products where category='perfumery'")
q("category", "Which category has the most products in the product table? Give category and product count.", "select category, count(*) n from dim_products group by 1 order by n desc limit 1")
q("category", "Among categories with at least 1000 items sold (all statuses), which has the highest average item price? Give category and average price (2 decimals).", f"select p.category, round(avg(i.price),2) a from {PROD} group by 1 having count(*)>=1000 order by a desc limit 1")
q("category", "What is the average product weight in grams for the category furniture_decor, rounded to 2 decimals?", "select round(avg(weight_g),2) from dim_products where category='furniture_decor'")
q("category", "What was the revenue of bed_bath_table in 2018, rounded to 2 decimals?", f"select round(sum(i.price),2) from {PROD} where o.{R} and p.category='bed_bath_table' and year(o.purchase_date)=2018")
q("category", "What percentage (0-100, 2 decimals) of total item revenue comes from the category health_beauty?", f"select round(100.0*sum(i.price) filter (where p.category='health_beauty')/sum(i.price),2) from {PROD} where o.{R}")
q("category", "How many items were sold (all statuses) whose product category is unknown?", f"select count(*) from {PROD} where p.category='unknown'")
q("category", "Which 3 categories have the lowest average review score among categories with at least 500 reviewed orders? Count each order once per category. Give category and average score (2 decimals), lowest first.", f"with x as (select distinct i.order_id, p.category, o.review_score from {PROD} where o.review_score is not null) select category, round(avg(review_score),2) a from x group by 1 having count(*)>=500 order by a limit 3", True)
# --- sellers
q("seller", "How many sellers are located in the state SP?", "select count(*) from dim_sellers where state='SP'")
q("seller", "Top 5 seller states by number of sellers: state and seller count, highest first.", "select state, count(*) n from dim_sellers group by 1 order by n desc limit 5", True)
q("seller", "Top 5 sellers by revenue: seller_id and revenue (2 decimals), highest first.", f"select i.seller_id, round(sum(i.price),2) r from {ITEMS} where o.{R} group by 1 order by r desc limit 5", True)
q("seller", "How much revenue did sellers located in SP make, rounded to 2 decimals?", f"select round(sum(i.price),2) from {SELL} where o.{R} and s.state='SP'")
q("seller", "How many sellers have at least one revenue order item?", f"select count(distinct i.seller_id) from {ITEMS} where o.{R}")
q("seller", "How many sellers sold more than 100 items (all statuses)?", "select count(*) from (select seller_id from fct_order_items group by 1 having count(*)>100)")
q("seller", "What is the average number of items sold per seller (all statuses), rounded to 2 decimals?", "select round(count(*)*1.0/count(distinct seller_id),2) from fct_order_items")
q("seller", "What percentage (0-100, 2 decimals) of item revenue is made by the 10 biggest sellers?", f"with s as (select i.seller_id, sum(i.price) r from {ITEMS} where o.{R} group by 1) select round(100.0*(select sum(r) from (select r from s order by r desc limit 10))/sum(r),2) from s")
# --- customers and geography
q("geo", "Top 5 customer states by number of orders: state and order count, highest first.", f"select c.state, count(*) n from {CUST} group by 1 order by n desc limit 5", True)
q("geo", "Top 5 customer states by revenue: state and revenue (2 decimals), highest first.", f"select c.state, round(sum(o.items_value),2) r from {CUST} where o.{R} group by 1 order by r desc limit 5", True)
for state in ("SP", "RJ", "BA"):
    q("geo", f"How many orders came from customers in state {state}?", f"select count(*) from {CUST} where c.state='{state}'")
q("geo", "What is the average order value for customers in state MG, rounded to 2 decimals?", f"select round(sum(o.items_value)/count(*),2) from {CUST} where o.{R} and o.item_count>0 and c.state='MG'")
q("geo", "Which customer city has the most orders? Give city and order count.", f"select c.city, count(*) n from {CUST} group by 1 order by n desc limit 1")
q("geo", "How many distinct customer states are there?", "select count(distinct state) from dim_customers")
q("geo", "How many people placed more than one order?", f"select count(*) from (select c.customer_key from {CUST} group by 1 having count(*)>1)")
q("geo", "What percentage (0-100, 2 decimals) of people placed more than one order?", f"select round(100.0*avg((n>1)::int),2) from (select c.customer_key, count(*) n from {CUST} group by 1)")
q("geo", "What is the largest number of orders placed by a single person?", f"select max(n) from (select count(*) n from {CUST} group by c.customer_key)")
q("geo", "How many orders were delivered to customers in a state where the same state also has at least 100 sellers?", f"select count(*) from {CUST} where o.order_status='delivered' and c.state in (select state from dim_sellers group by 1 having count(*)>=100)")
# --- delivery
q("delivery", "What is the late delivery rate as a percentage (0-100, 2 decimals)?", "select round(100.0*avg(is_late::int),2) from fct_orders")
q("delivery", "How many orders were delivered late?", "select count(*) from fct_orders where is_late")
q("delivery", "What is the average delivery time in days for delivered orders, rounded to 2 decimals?", "select round(avg(delivery_days),2) from fct_orders where order_status='delivered'")
q("delivery", "What was the late delivery rate (percentage, 2 decimals) for orders purchased in 2017?", "select round(100.0*avg(is_late::int),2) from fct_orders where year(purchase_date)=2017")
q("delivery", "Late delivery rate by customer state for the 5 worst states among states with at least 500 delivered orders: state and rate (percentage, 2 decimals), highest first.", f"select c.state, round(100.0*avg(o.is_late::int),2) r from {CUST} where o.is_late is not null group by 1 having count(*)>=500 order by r desc limit 5", True)
q("delivery", "What is the average delivery time in days for delivered orders to state SP, rounded to 2 decimals?", f"select round(avg(o.delivery_days),2) from {CUST} where o.order_status='delivered' and c.state='SP'")
q("delivery", "How many delivered orders took more than 30 days to arrive?", "select count(*) from fct_orders where order_status='delivered' and delivery_days>30")
q("delivery", "Which purchase month (YYYY-MM) with at least 1000 delivered orders had the highest late delivery rate? Give month and rate (percentage, 2 decimals).", "select strftime(purchase_date,'%Y-%m'), round(100.0*avg(is_late::int),2) r from fct_orders where is_late is not null group by 1 having count(*)>=1000 order by r desc limit 1")
q("delivery", "On average how many days before the estimated date do delivered orders arrive? Use calendar days, positive means early, 2 decimals.", "select round(avg(date_diff('day', delivered_customer_at::date, estimated_delivery_date)),2) from fct_orders where order_status='delivered'")
q("delivery", "What is the average number of days from purchase to handover to the carrier for delivered orders, using calendar days, 2 decimals?", "select round(avg(date_diff('day', purchased_at, delivered_carrier_at)),2) from fct_orders where order_status='delivered'")
q("delivery", "What is the longest delivery time in days?", "select max(delivery_days) from fct_orders")
# --- payments
q("payment", "Number of payments per payment type: type and count.", "select payment_type, count(*) from fct_payments group by 1")
q("payment", "Total payment value per payment type: type and total (2 decimals).", "select payment_type, round(sum(payment_value),2) from fct_payments group by 1")
q("payment", "What percentage (0-100, 2 decimals) of total payment value was paid by credit card?", "select round(100.0*sum(payment_value) filter (where payment_type='credit_card')/sum(payment_value),2) from fct_payments")
q("payment", "What is the average number of installments for credit card payments, rounded to 2 decimals?", "select round(avg(installments),2) from fct_payments where payment_type='credit_card'")
q("payment", "What is the maximum number of installments on any payment?", "select max(installments) from fct_payments")
q("payment", "How many credit card payments used more than 6 installments?", "select count(*) from fct_payments where payment_type='credit_card' and installments>6")
q("payment", "How many orders have more than one payment record?", "select count(*) from (select order_id from fct_payments group by 1 having count(*)>1)")
q("payment", "How many distinct orders used at least one voucher?", "select count(distinct order_id) from fct_payments where payment_type='voucher'")
q("payment", "What is the average value of a boleto payment, rounded to 2 decimals?", "select round(avg(payment_value),2) from fct_payments where payment_type='boleto'")
q("payment", "What is the total payment value of all payments, rounded to 2 decimals?", "select round(sum(payment_value),2) from fct_payments")
# --- reviews
q("review", "What is the average review score per order (using the order's latest review), 2 decimals?", "select round(avg(review_score),2) from fct_orders")
q("review", "How many orders have each review score? Score and order count, ignoring orders without a review.", "select review_score, count(*) from fct_orders where review_score is not null group by 1")
q("review", "What percentage (0-100, 2 decimals) of reviewed orders got a score of 5?", "select round(100.0*avg((review_score=5)::int),2) from fct_orders where review_score is not null")
q("review", "Compare the average review score of late and on-time delivered orders: is_late and average score (2 decimals).", "select is_late, round(avg(review_score),2) from fct_orders where is_late is not null group by 1")
q("review", "How many review rows include a written comment?", "select count(*) from fct_reviews where has_comment")
q("review", "How many orders have no review?", "select count(*) from fct_orders where review_score is null")
q("review", "How many orders have more than one review row?", "select count(*) from (select order_id from fct_reviews group by 1 having count(*)>1)")
q("review", "Average review score per customer state for states with at least 2000 reviewed orders: state and score (2 decimals).", f"select c.state, round(avg(o.review_score),2) from {CUST} where o.review_score is not null group by 1 having count(*)>=2000")
# --- multi-step
q("advanced", "Month-over-month revenue growth percentage for 2018 months January to August, compared with the previous month: month YYYY-MM and growth (2 decimals), in month order. January compares with December 2017.", f"with m as (select strftime(purchase_date,'%Y-%m') mon, sum(items_value) r from fct_orders where {R} group by 1), g as (select mon, round(100.0*(r-lag(r) over (order by mon))/lag(r) over (order by mon),2) g from m) select * from g where mon between '2018-01' and '2018-08' order by mon", True)
q("advanced", "For each year, the top category by revenue: year, category, revenue (2 decimals).", f"select year(o.purchase_date) y, p.category, round(sum(i.price),2) r from {PROD} where o.{R} group by 1,2 qualify row_number() over (partition by y order by r desc)=1")
q("advanced", "What is the average number of items per order, for orders with at least one item, 2 decimals?", "select round(avg(item_count),2) from fct_orders where item_count>0")
q("advanced", "How many orders contain items from two or more different sellers?", "select count(*) from (select order_id from fct_order_items group by 1 having count(distinct seller_id)>1)")
q("advanced", "What percentage (0-100, 2 decimals) of items were shipped by a seller in the same state as the customer? All order statuses.", "select round(100.0*avg((s.state=c.state)::int),2) from fct_order_items i join fct_orders o using(order_id) join dim_customers c using(customer_id) join dim_sellers s using(seller_id)")
q("advanced", "Average delivery days for delivered order items where seller and customer are in the same state versus different states: same_state (true/false) and average (2 decimals).", "select s.state=c.state, round(avg(o.delivery_days),2) from fct_order_items i join fct_orders o using(order_id) join dim_customers c using(customer_id) join dim_sellers s using(seller_id) where o.order_status='delivered' group by 1")
q("advanced", "On which weekday (English name) are the most orders placed? Give weekday and order count.", "select dayname(purchase_date), count(*) n from fct_orders group by 1 order by n desc limit 1")
q("advanced", "Revenue for orders paid at least partly by boleto, rounded to 2 decimals.", f"select round(sum(items_value),2) from fct_orders where {R} and order_id in (select order_id from fct_payments where payment_type='boleto')")
q("advanced", "How many orders have a total payment value that differs from items plus freight by more than 1 BRL, among orders that have items and payments?", "select count(*) from fct_orders where item_count>0 and payment_value is not null and abs(payment_value-items_value-freight_value)>1")
q("advanced", "What is total freight as a percentage (0-100, 2 decimals) of total item value on revenue orders?", f"select round(100.0*sum(freight_value)/sum(items_value),2) from fct_orders where {R}")


if __name__ == "__main__":
    rows = [
        {"id": f"q{n:03d}", "category": c, "question": text, "sql": sql, **({"ordered": True} if o else {})}
        for n, (c, text, sql, o) in enumerate(Q, 1)
    ]
    Path(__file__).with_name("questions.yml").write_text(yaml.safe_dump(rows, sort_keys=False, width=100))
    print(len(rows), "questions written")
