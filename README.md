# Tenax - FastAPI Tenant Management System

Tenax is a modern, high-performance, asynchronous FastAPI backend application designed to provide multi-tenant management capabilities. The system supports superuser administration, company-level tenant portals, employee management, custom role-based access control (RBAC), resource booking, and food ordering functionalities.
![alt text](image.png)
## Quick Start

### 1. Clone the Repository
```bash
git clone <repository_url>
cd workctrl
```

### 2. Prerequisites and Dependencies
You need Python 3.12+ installed. The dependencies are tracked in `pyproject.toml` and locked in `requirements.txt`.

Required packages include:
`fastapi`, `uvicorn[standard]`, `sqlalchemy`, `pydantic`, `pydantic-settings`, `alembic`, `redis`, `python-jose[cryptography]`, `passlib[argon2,bcrypt]`, `python-multipart`, `python-dotenv`, `email-validator`, `psycopg2-binary`, `python-slugify`, `pyjwt[crypto]`, `bcrypt`, `asyncpg`.

### 3. Installation and Setup
**Install dependencies**:
Using `pip`:
```bash
pip install -r requirements.txt
```
*(Alternatively, you can use `uv pip install -r requirements.txt` if you use `uv`.)*

### 4. Database Setup
Ensure your PostgreSQL database is running. Apply the database migrations to set up the schema:
```bash
alembic upgrade head
```

### 5. Run the Server
Start the FastAPI application using Uvicorn with hot-reloading enabled:
```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

## Technology Stack

The application leverages a modern Python web stack designed for speed, type safety, and maintainability:

*   **FastAPI**: The core web framework. Chosen for its extreme performance, built-in validation, asynchronous support (`async`/`await`), and automatic generation of OpenAPI specifications.
*   **Uvicorn**: An ASGI web server implementation for Python, used to serve the FastAPI application.
*   **SQLAlchemy (Async)**: The Object-Relational Mapper (ORM). Used in async mode (`asyncpg`) to interact with the database without blocking the event loop.
*   **Alembic**: Database migration tool used alongside SQLAlchemy to manage schema changes over time.
*   **Pydantic**: Used for data validation, serialization, and settings management via standard Python type hints.
*   **PostgreSQL**: The target relational database, utilizing `asyncpg` for high-performance async queries.
*   **PyJWT & Passlib**: Used for stateless Authentication. Passlib handles secure password hashing (Argon2/Bcrypt), while PyJWT generates and verifies JSON Web Tokens.

## Architecture and Request Life Cycle

The system follows a standard, decoupled API architecture. The life cycle of a typical request is as follows:

1.  **Request Reception**: An HTTP request reaches the Uvicorn ASGI server and is routed by FastAPI to the appropriate path operation.
2.  **Dependency Injection**: Before executing the endpoint logic, FastAPI resolves all declared dependencies. This typically involves:
    *   Creating and yielding an asynchronous database session.
    *   Extracting the `Bearer` token from the `Authorization` header.
    *   Validating the JWT, verifying the user's existence in the database, and enforcing role/permission boundaries (e.g., `get_current_user`, `get_current_superuser`).
3.  **Business Logic Execution**: The router function executes. It performs CRUD operations using the injected SQLAlchemy async session, interacting with the underlying database models.
4.  **Response Serialization**: SQLAlchemy model instances returned by the business logic are automatically validated and serialized into JSON by Pydantic response models.
5.  **Response Dispatch**: The final JSON response is dispatched back to the client with the appropriate HTTP status code.

## Authentication and Authorization

Tenax uses stateless JSON Web Token (JWT) based authentication.

*   **Authentication**: Users (Employees, Company Admins, or Superusers) authenticate by providing their credentials (email and password) to the appropriate `/auth/` endpoints. Upon successful verification, the server issues a JWT.
*   **Authorization**: Subsequent requests must include this JWT in the `Authorization: Bearer <token>` header. The application uses FastAPI's dependency injection system to decode the token, identify the user context, and restrict access based on the user's role and associated permissions.


## User Workflows and Request Life Cycles

To understand the system deeply from the perspective of its users, here is how the frontend and backend interact for each major role, detailing the full lifecycle from request to database execution.

### 1. Superuser Workflow
**Role Overview**: The Platform Administrator has global oversight over all tenants, system configuration, and global resources.
**Permissions & Scope**: Implicit absolute permissions. Bypasses granular string-based checks. Can access `/superuser/*` endpoints to manage registrations, global resources, and delete tenants. Access is strictly enforced by the `get_current_superuser` dependency which requires `is_superuser == True`.
**Request Life Cycle (Example: Approving a Tenant)**:
1. **Client Action**: The superuser logs in and clicks "Approve" on a pending company registration. The frontend sends a `POST /superuser/applications/{company_id}/approve` request with their JWT in the `Authorization` header.
2. **Backend Authentication & Authorization**: FastAPI intercepts the request. The `get_current_superuser` dependency runs. It parses the JWT, queries the database for the user ID, and strictly verifies `user.is_superuser == True`. If this check fails, the request aborts instantly with a `403 Forbidden`.
3. **Database Interaction**: The router function opens an async SQLAlchemy transaction. It queries the `Company` table for the target tenant. It updates the `approval_status` column from `PENDING` to `APPROVED`. It then commits the transaction to the PostgreSQL database.
4. **Data Serialization**: The updated `Company` database object is passed through the Pydantic `CompanyResponse` schema. This step automatically filters out any sensitive backend data (like hashed passwords) and formats the output.
5. **Response Delivery**: A `200 OK` JSON response is dispatched. The frontend receives it, displays a success toast notification, and dynamically updates the DOM to remove the company from the "Pending" list without requiring a full page reload.

### 2. Tenant Workflow (Company Admins & Restaurant Owners)
**Role Overview**: The primary customers of the platform. A corporate company managing its employees, or a restaurant managing its food menu.
**Permissions & Scope**: Implicit tenant-level administrative scope. Can manage employees, assign roles (`/employees/*`), and create custom roles (`/roles/*`), or if it's a restaurant, manage the menu (`/food/menu`). Data access is strictly isolated: backend dependencies (`get_current_company`) implicitly append `where company_id = {admin_company_id}` to all queries, preventing access to other tenants' data.
**Request Life Cycle (Example: Assigning a Role to an Employee)**:
1. **Client Action**: A Company Admin selects an employee and assigns them a newly created "Manager" role. The frontend dispatches a `PATCH /employees/{employee_id}` request containing the `role_id` JSON payload.
2. **Backend Authentication & Authorization**: The `get_current_tech_company` dependency intercepts the request. It decodes the JWT, finds the corresponding user, and verifies they belong to a company (`user.company_id` is not null) and possess administrator privileges (`user.is_company_admin == True`).
3. **Validation & Execution**: The backend executes crucial tenant isolation checks. It validates that both the requested `employee_id` and `role_id` belong to the *exact same* `company_id` as the administrator making the request. This ensures strict multi-tenant data isolation. It then updates the employee's `role_id` foreign key and calls `await db.commit()`.
4. **Data Serialization**: The updated employee record is serialized, including eagerly loaded nested relationship data (like the role's name and permissions), via Pydantic schemas.
5. **Response Delivery**: The updated employee JSON is returned. The frontend parses the new data and updates the administrative dashboard to reflect the new role assignment immediately.

### 3. Employee Workflow
**Role Overview**: The end-user belonging to a specific tenant company. They use the platform to book global resources (like meeting rooms) and order food.
**Permissions & Scope**: Governed by granular, string-based permissions assigned via Custom Roles by their company admin. The application uses a `require_permission("permission_string")` dependency which reads the permissions dynamically assigned to the employee's `role_id`.
Current required permissions include:
- `book_meeting_room`: Required to fetch availability and book global resources.
- `order_food`: Required to view restaurant menus and place food orders.

1. **Client Action**: An employee selects a food item, specifies a quantity, and clicks "Order". The frontend sends a `POST /food/orders` request containing a payload of `{ items: [{food_item_id, quantity}] }`.
2. **Backend Authentication**: The `get_current_active_user` dependency runs, validating the JWT to ensure the employee's account hasn't been deactivated by their company admin.
3. **Business Logic & Concurrency Control**:
   - The router queries the database for the requested `FoodItem`.
   - It executes business logic to ensure `FoodItem.stock >= requested_quantity`.
   - If stock is sufficient, it deducts the stock locally in memory, creates new `FoodOrder` and `FoodOrderItem` records linking the user to the restaurant, and attempts to commit the transaction.
  
4. **Error Handling & Response**:
   - If a race condition occurs, SQLAlchemy throws a `StaleDataError`. The FastAPI backend catches this specific exception and transforms it into a `409 Conflict` HTTP response.
   - If successful, the database transaction finalizes, locking in the order and the safely deducted stock. The new order is serialized.
5. **Client Rendering**: The frontend handles the response asynchronously. On success, it redirects the employee to their "My Bookings & Orders" view. On a `409 Conflict`, it intercepts the error, alerts the user that the stock changed while they were ordering, and dynamically refreshes the menu view to display the newest inventory.

## API Documentation (Routes and Endpoints)


The application features several decoupled routers managing different domains of the system. Interactive OpenAPI documentation is automatically available at `/docs` when the server is running.

### 1. Auth (`/auth`)
Handles user registration, login, and token generation.
*   `POST /auth/superuser/login`: Authenticate as a platform administrator.
*   `POST /auth/company/register`: Register a new tenant company.
*   `POST /auth/company/login`: Authenticate as a company administrator.
*   `POST /auth/employee/login`: Authenticate as an employee within a specific company.

### 2. Bookings (`/bookings`)
Allows users to reserve physical resources.
*   `POST /bookings/`: Create a new reservation for a resource.
*   `GET /bookings/my-bookings`: Retrieve all bookings for the currently authenticated user.
*   `PATCH /bookings/{booking_id}/cancel`: Cancel an active booking.

### 3. Employees (`/employees`)
Provides tenant administrators the ability to manage their workforce.
*   `GET /employees/`: List all employees within the tenant's company.
*   `PATCH /employees/{employee_id}`: Update an employee's details or assign custom roles.

### 4. Food & Menu (`/food`)
Handles restaurant discovery, menu management, and order processing.
*   `GET /food/restaurants`: List available restaurants/food providers.
*   `GET /food/menu`: Retrieve the public menu items.
*   `POST /food/orders`: Submit a new food order
*   `POST /food/menu`: Add a new item to the menu (Restaurant Admin only).
*   `PUT /food/menu/{item_id}`: Update an existing menu item.
*   `DELETE /food/menu/{item_id}`: Remove an item from the menu.

### 5. Resources (`/resources`)
Public-facing endpoints to query bookable resources.
*   `GET /resources/`: List all bookable resources globally available.
*   `GET /resources/{resource_id}/availability`: Check the availability schedule of a specific resource.

### 6. Roles (`/roles`)
Manages Custom Role-Based Access Control (RBAC) within a tenant.
*   `GET /roles/permissions`: List all available granular permissions.
*   `GET /roles/`: List all custom roles defined by the company.
*   `POST /roles/`: Create a new role with specific permissions.
*   `PUT /roles/{role_id}`: Update an existing role.
*   `DELETE /roles/{role_id}`: Delete a custom role.

### 7. Superuser (`/superuser`)
Highly restricted endpoints strictly for platform administrators to govern the system.
*   `GET /superuser/applications`: View pending company registrations.
*   `POST /superuser/applications/{company_id}/approve`: Approve a company registration.
*   `POST /superuser/applications/{company_id}/reject`: Reject a company registration.
*   `GET /superuser/tenants`: List all active, approved tenants on the platform.
*   `DELETE /superuser/tenants/{company_id}`: Permanently delete a tenant and all associated data.
*   `GET /superuser/resources`: List all global resources.
*   `POST /superuser/resources`: Create a new global resource (e.g., meeting rooms).
*   `PUT /superuser/resources/{resource_id}`: Modify a global resource.
*   `DELETE /superuser/resources/{resource_id}`: Remove a global resource.
