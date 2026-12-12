# Amul Parlour Pre-Order Desk

## 1\. Project Overview

The Amul Parlour Pre-Order Desk is a role-based
backend application that allows customers to reserve
products from parlours before visiting.

The application supports:

* Customer registration and login
* Parlour manager and administrator roles
* Product and stock management
* Order creation and cancellation
* Revenue analytics
* Complaint classification
* Similar complaint search
* Web-based console

## 2\. Technologies Used

* Python
* FastAPI
* SQLAlchemy
* SQLite
* Pydantic
* JWT Authentication
* HTML
* CSS
* JavaScript
* Pytest

## 3\. High-Level Design (HLD)

### Components

1. Browser Console:
Provides the user interface.
2. FastAPI Application:
Handles API requests and business logic.
3. SQLAlchemy:
Connects the application to the database.
4. SQLite:
Stores users, parlours, products, orders and complaints.
5. Mock AI:
Classifies complaints and generates embeddings offline.

### Customer Order Flow

1. Customer logs in.
2. Browser sends the request to FastAPI.
3. FastAPI validates the authentication token.
4. The order request is validated.
5. SQLAlchemy checks the database.
6. Product stock is checked and reserved.
7. The order is stored in SQLite.
8. FastAPI returns the order response.

## 4\. Low-Level Design (LLD)

### Database Tables

|Table|Primary Key|Purpose|
|-|-|-|
|parlours|id|Stores parlour information|
|users|id|Stores user information|
|products|id|Stores products and stock|
|orders|id|Stores customer orders|
|order\_items|order\_id, product\_id|Stores order products|
|complaints|id|Stores customer complaints|

### Order Status State Machine

|Current Status|Allowed Next Status|
|-|-|
|placed|accepted, cancelled|
|accepted|preparing, cancelled|
|preparing|ready|
|ready|collected|
|collected|None|
|cancelled|None|

## 5\. SQL Analytics

### Q1: Collected Orders and Revenue

|Parlour|Orders|Revenue|
|-|-:|-:|
|Kothrud|52|31405|
|Vidyanagar|44|30370|
|Navrangpura|54|27349|
|Karol Bagh|26|19095|
|Indiranagar|31|9454|

### Q2: Revenue Greater Than 20000

|Parlour|Revenue|
|-|-:|
|Kothrud|31405|
|Vidyanagar|30370|
|Navrangpura|27349|

### Q3a: Parlour Without Orders

|ID|Parlour|Order Count|Total Rows|
|-|-|-:|-:|
|6|Salt Lake Parlour|0|1|

### Q3b: Products Never Ordered

Product IDs: 25, 26, 27, 28, 29, 30.

### Q4: Top Five Customers

|Customer|Orders|Total Spent|Average|
|-|-:|-:|-:|
|Dev Das|13|9101|700.1|
|Arjun Kulkarni|10|6798|679.8|
|Yash Singh|9|6535|726.1|
|Manav Reddy|9|6310|701.1|
|Rohan Singh|7|6230|890.0|

### Q5: Top Three Products

|Product|Units Sold|
|-|-:|
|Kool Cafe 200 ml|74|
|Butter 100 g|63|
|Ghee 500 ml|59|

## 6\. Detailed Database Schema

### 1\. Parlours

|Column|Type|Constraint|
|-|-|-|
|id|INTEGER|Primary Key|
|name|VARCHAR|NOT NULL|
|city|VARCHAR|NOT NULL|

### 2\. Users

|Column|Type|Constraint|
|-|-|-|
|id|INTEGER|Primary Key|
|full\_name|VARCHAR|NOT NULL|
|email|VARCHAR|UNIQUE, NOT NULL|
|role|VARCHAR|NOT NULL, CHECK constraint|
|parlour\_id|INTEGER|Foreign Key, NULL allowed|
|hashed\_password|VARCHAR|NOT NULL|

Role CHECK:
customer, parlour\_manager, admin.

### 3\. Products

|Column|Type|Constraint|
|-|-|-|
|id|INTEGER|Primary Key|
|parlour\_id|INTEGER|Foreign Key|
|name|VARCHAR|Product name|
|category|VARCHAR|Product category|
|price\_inr|INTEGER|CHECK price\_inr > 0|
|stock|INTEGER|CHECK stock >= 0|

### 4\. Orders

|Column|Type|Constraint|
|-|-|-|
|id|INTEGER|Primary Key|
|customer\_id|INTEGER|Foreign Key|
|parlour\_id|INTEGER|Foreign Key|
|pickup\_slot|VARCHAR|Pickup time|
|status|VARCHAR|Order status|
|placed\_on|DATE|Order date|
|total\_inr|INTEGER|Total price|

### 5\. Order Items

|Column|Type|Constraint|
|-|-|-|
|order\_id|INTEGER|Foreign Key, Composite Primary Key|
|product\_id|INTEGER|Foreign Key, Composite Primary Key|
|quantity|INTEGER|Quantity ordered|
|unit\_price\_inr|INTEGER|Price at order time|

Composite Primary Key:
(order\_id, product\_id)

### 6\. Complaints

|Column|Type|Constraint|
|-|-|-|
|id|INTEGER|Primary Key|
|customer\_id|INTEGER|Foreign Key|
|parlour\_id|INTEGER|Foreign Key|
|text|TEXT|Complaint text|
|true\_category|VARCHAR|Nullable|
|true\_priority|VARCHAR|Nullable|
|created\_on|DATE|Complaint date|
|category|VARCHAR|AI category|
|priority|VARCHAR|AI priority|
|sentiment|VARCHAR|AI sentiment|
|summary|VARCHAR|Complaint summary|
|needs\_review|BOOLEAN|Review flag|
|embedding|TEXT|JSON embedding list|

## 7\. Order Status State Machine

|From|Allowed To|
|-|-|
|placed|accepted, cancelled|
|accepted|preparing, cancelled|
|preparing|ready|
|ready|collected|
|collected|No further transition|
|cancelled|No further transition|

## 8\. Database Relationships

1. One parlour can have many products.
2. One parlour can have many orders.
3. One user can place many orders.
4. One order can contain many order items.
5. One product can appear in many order items.
6. One customer can submit many complaints.
7. One parlour can receive many complaints.



## Authentication Test Results

Command:
pytest tests/test\_auth.py -v

Result:
12 passed, 1 warning in 3.21s

Python version:
Python 3.14.6

Authentication, JWT verification, password security,
role permissions and request middleware tests passed.





## 9. Complaint Triage Evaluation

### Baseline Evaluation (TRIAGE_EXTRA_RULE disabled)

- Category accuracy: 57/60 (95%)
- Priority accuracy: 52/60 (86.67%)
- Both correct: 49/60
- Wrong category IDs: 14, 29, 44

### Evaluation with TRIAGE_EXTRA_RULE enabled

- Category accuracy: 60/60 (100%)
- Priority accuracy: 52/60 (86.67%)
- Both correct: 52/60
- Wrong category IDs: None

### Additional Rule

When enabled, complaints containing "Nobody at the counter helped me" are classified as staff.

The rule is disabled by default and can be enabled using TRIAGE_EXTRA_RULE=on.

### Failure Analysis and Limitation

The additional rule is based on a specific phrase in the evaluation dataset. It may not generalize to differently worded staff complaints. Improved accuracy on this dataset does not guarantee better performance on unseen complaints.

## 10. Run Guide

### Install dependencies

```bash
python -m pip install -r requirements.txt
```

### Start the application

```bash
uv run fastapi dev app/main.py
```

### Open API documentation

Open this URL in your browser:

http://127.0.0.1:8000/docs

### Run automated tests

```bash
pytest tests -v
```

## 11. Verification Log

- Automated test command: `pytest tests -v`
- Result: **21 passed in 8.34s**
- Authentication tests: 12 passed, 1 warning.
- Python version: **Python 3.14.6**
- Git branch: `main`
- Git working tree: clean after commit and push.
- Triage baseline and additional-rule evaluations completed.
- SQL analytics verification completed.