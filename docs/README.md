## User stories

### 1. Place and change a monthly order
As a **customer**, I want to **fill my cart, place my monthly order and change it until ordering closes**, so I **get exactly what my household needs on the 3rd**.

**Acceptance criteria**
- From the 1st until 11:59 PM on the 25th (the 23rd in February), I should be able to add items with ADD and change amounts with - and +, in both the shop and the cart.
- When I place my order, my cart should empty and the order should show up on My orders. If I add anything after that, it goes into a new cart.
- I should be able to use Modify on My orders to change amounts until ordering closes. After that, the server should reject any changes.
- Until 12:00 PM the day after ordering closes, I should be able to cancel the whole order or any single item and get all my money back. After that, I can only cancel items marked cancellable, and SSWAD keeps the delivery cost and 10% of the profit out of the refund.
- Every cancel should ask "Are you sure?" and offer only Yes and No.

### 2. Set monthly costs and see prices
As the **owner**, I want to **enter the warehouse address, fuel price and agent pay rates each month**, so **SSWAD can work out each item's delivery cost and customer price**.

**Acceptance criteria**
- Each item should show its delivery cost per unit, my profit per unit and the customer price.
- The customer price should be the store price minus half of (store price - wholesale price - delivery cost). The other half is my profit.
- The van route should be a round trip by road from the warehouse to every customer and back.
- If an item has no margin, it should show in red and customers shouldn't see it.
- Prices should update as soon as I save a change.

### 3. Load the van
As a **loading agent**, I want **one list of what goes on the van, last stop first**, so I can **load quickly and get it right**.

**Acceptance criteria**
- The list should show each stop's items in reverse delivery order.
- I should be able to tick off each line as I load it, and depot stock should drop when I do.
- The list shouldn't show any prices or payment details.

### 4. Deliver the orders
As a **driver**, I want to **see which items go to which door**, so I can **deliver everything on the 3rd without mixing up orders**.

**Acceptance criteria**
- Stops should be listed nearest first. Each one shows the address, the customer's first name and the items.
- I should be able to mark a stop Delivered or Not delivered. Those are the only two options.
- I should never see phone numbers, emails, prices or card details.

### 5. Save an address and check out
As a **customer**, I want to **save my address and check at checkout where my order is going and which card pays for it**, so **it reaches the right door and the right card is charged**.

**Acceptance criteria**
- The Address page should find my street, city and ZIP on the map and tell me how many road miles I am from the warehouse.
- If SSWAD can't find my address, or it has no ZIP, it shouldn't save it, and it should tell me what went wrong.
- Checkout should show my saved address and the card that will be charged. I shouldn't be able to place an order until I've saved an address.

### 6. Enter stock
As a **wholesaler**, I want to **enter how many units of each item I can supply**, so **customers never order more than I have**.

**Acceptance criteria**
- I should see every item and how many of it the owner needs to buy.
- SSWAD should only accept whole numbers, 0 or higher.
- If a customer asks for more than is left, they should see "Only N left this month".

## Misuser stories

### 1. Changing the price
As a **dishonest customer**, I want to **change the item price in my request**, so I **pay less than the real price**.

**Mitigation criteria**
- The server will ignore any price the browser sends and always use the price in the database.

### 2. Opening a neighbor's order
As a **nosy customer**, I want to **change the order number in the address bar**, so I can **see, change or cancel a neighbor's order**.

**Mitigation criteria**
- When SSWAD looks up an order, it should only search the logged in customer's own orders.
- Someone else's order should return a 404, exactly like an order that doesn't exist.

### 3. Lowering prices in the Admin
As a **dishonest customer**, I want to **open the /admin pages**, so I can **lower item prices before I order**.

**Mitigation criteria**
- Only the owner should be able to open the Admin. A customer who tries gets sent to the login page and can't change anything.
- Customers shouldn't have permission to change items or prices anywhere in SSWAD.
- Every change to an item or price should go into an audit log that nobody can edit or delete, the admin included.

### 4. Guessing the owner's password
As an **attacker**, I want to **keep guessing passwords**, so I can **get into the owner's account**.

**Mitigation criteria**
- After a few wrong passwords in a row, SSWAD should lock the account for a while.
- New passwords should be long, and SSWAD should turn down common ones.

### 5. Using a computer someone left logged in
As **someone using a shared computer**, I want to **open SSWAD where the last customer forgot to log out**, so I can **see and change their orders**.

**Mitigation criteria**
- After 30 minutes with no user activity (clicks, form submits or page loads), SSWAD ends the session and sends the user back to the login page.
- The login cookie is a session cookie, so it's gone once the browser closes.
- The login cookie is set with `HttpOnly`, so scripts on the page can't read it.

### 6. Faking a payment
As an **attacker**, I want to **send a fake "payment succeeded" message**, so I can **get groceries without paying**.

**Mitigation criteria**
- Only two things can mark an order paid: the server's monthly job, which only does it after 12:00 PM the day after ordering closes, and the owner in the Admin. No customer page or URL can do it, so there's nowhere to send a fake message.

### 7. Ticking items without loading them
As a **dishonest loading agent**, I want to **tick items as loaded without loading them**, so I can **hide stock I've taken**.

**Mitigation criteria**
- SSWAD writes a log entry every time a loader ticks an item. The entry records the loader's name, the item and the amount. Nobody can edit or delete these entries, including the owner.
- Depot stock should drop with each tick, so the owner can compare it with a count of the shelves.