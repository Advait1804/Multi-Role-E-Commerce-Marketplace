"""Seed script to populate initial categories, users, and products with product images."""

from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import inspect, text

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from app.models.category_model import CategoryModel  # noqa: E402
from app.models.price_history_model import PriceHistoryModel  # noqa: E402
from app.models.product_model import ProductModel  # noqa: E402
from app.models.supplier_profile_model import SupplierProfileModel  # noqa: E402
from app.models.user_model import UserModel  # noqa: E402
from app.services.auth_service import AuthService  # noqa: E402


def _ensure_product_image_assets() -> dict[str, str]:
    """Create crisp vector hardware illustrations in backend/uploads for seeded products."""
    upload_dir = BASE_DIR / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)

    svgs = {
        "esp32_board.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 240">
  <rect x="60" y="25" width="200" height="190" rx="12" fill="#18181b" stroke="#0f172a" stroke-width="4"/>
  <rect x="105" y="42" width="110" height="72" rx="6" fill="#cbd5e1" stroke="#64748b" stroke-width="2"/>
  <text x="160" y="83" font-family="monospace" font-size="16" font-weight="bold" fill="#0f172a" text-anchor="middle">ESP32-WROOM</text>
  <rect x="132" y="135" width="56" height="40" rx="4" fill="#334155"/>
  <rect x="138" y="192" width="44" height="24" rx="3" fill="#94a3b8"/>
  <g fill="#facc15">
    <circle cx="76" cy="50" r="5"/><circle cx="76" cy="70" r="5"/><circle cx="76" cy="90" r="5"/>
    <circle cx="76" cy="110" r="5"/><circle cx="76" cy="130" r="5"/><circle cx="76" cy="150" r="5"/>
    <circle cx="76" cy="170" r="5"/><circle cx="76" cy="190" r="5"/>
    <circle cx="244" cy="50" r="5"/><circle cx="244" cy="70" r="5"/><circle cx="244" cy="90" r="5"/>
    <circle cx="244" cy="110" r="5"/><circle cx="244" cy="130" r="5"/><circle cx="244" cy="150" r="5"/>
    <circle cx="244" cy="170" r="5"/><circle cx="244" cy="190" r="5"/>
  </g>
  <circle cx="215" cy="175" r="7" fill="#00b4d8"/>
</svg>""",
        "pico_board.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 240">
  <rect x="85" y="20" width="150" height="200" rx="10" fill="#15803d" stroke="#14532d" stroke-width="4"/>
  <rect x="128" y="88" width="64" height="64" rx="4" fill="#0f172a"/>
  <text x="160" y="124" font-family="monospace" font-size="12" font-weight="bold" fill="#e2e8f0" text-anchor="middle">RP2040</text>
  <rect x="135" y="20" width="50" height="20" rx="2" fill="#cbd5e1"/>
  <rect x="142" y="54" width="36" height="18" rx="3" fill="#f8fafc" stroke="#64748b"/>
  <g fill="#fbbf24">
    <circle cx="100" cy="40" r="4.5"/><circle cx="100" cy="58" r="4.5"/><circle cx="100" cy="76" r="4.5"/>
    <circle cx="100" cy="94" r="4.5"/><circle cx="100" cy="112" r="4.5"/><circle cx="100" cy="130" r="4.5"/>
    <circle cx="100" cy="148" r="4.5"/><circle cx="100" cy="166" r="4.5"/><circle cx="100" cy="184" r="4.5"/>
    <circle cx="220" cy="40" r="4.5"/><circle cx="220" cy="58" r="4.5"/><circle cx="220" cy="76" r="4.5"/>
    <circle cx="220" cy="94" r="4.5"/><circle cx="220" cy="112" r="4.5"/><circle cx="220" cy="130" r="4.5"/>
    <circle cx="220" cy="148" r="4.5"/><circle cx="220" cy="166" r="4.5"/><circle cx="220" cy="184" r="4.5"/>
  </g>
</svg>""",
        "oled_display.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 240">
  <rect x="55" y="35" width="210" height="170" rx="10" fill="#1d4ed8" stroke="#1e3a8a" stroke-width="4"/>
  <rect x="75" y="68" width="170" height="106" rx="4" fill="#020617" stroke="#60a5fa" stroke-width="2"/>
  <text x="160" y="114" font-family="monospace" font-size="18" font-weight="bold" fill="#38bdf8" text-anchor="middle">128x64 OLED</text>
  <text x="160" y="140" font-family="monospace" font-size="12" fill="#22d3ee" text-anchor="middle">SSD1306 I2C</text>
  <g fill="#facc15">
    <circle cx="122" cy="50" r="5"/><circle cx="147" cy="50" r="5"/><circle cx="172" cy="50" r="5"/><circle cx="197" cy="50" r="5"/>
  </g>
  <circle cx="72" cy="50" r="6" fill="#fff"/><circle cx="248" cy="50" r="6" fill="#fff"/>
  <circle cx="72" cy="188" r="6" fill="#fff"/><circle cx="248" cy="188" r="6" fill="#fff"/>
</svg>""",
        "buck_converter.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 240">
  <rect x="50" y="55" width="220" height="130" rx="10" fill="#0f766e" stroke="#115e59" stroke-width="4"/>
  <rect x="115" y="82" width="62" height="62" rx="8" fill="#1e293b" stroke="#94a3b8" stroke-width="2"/>
  <text x="146" y="118" font-family="monospace" font-size="14" font-weight="bold" fill="#e2e8f0" text-anchor="middle">330</text>
  <circle cx="84" cy="120" r="20" fill="#020617" stroke="#94a3b8" stroke-width="2"/>
  <circle cx="234" cy="120" r="20" fill="#020617" stroke="#94a3b8" stroke-width="2"/>
  <rect x="190" y="75" width="22" height="28" fill="#2563eb"/>
  <circle cx="201" cy="84" r="5" fill="#fde047"/>
  <text x="160" y="170" font-family="monospace" font-size="12" font-weight="bold" fill="#ccfbf1" text-anchor="middle">LM2596 DC-DC</text>
</svg>""",
    }

    urls = {}
    for filename, content in svgs.items():
        (upload_dir / filename).write_text(content, encoding="utf-8")
        urls[filename] = f"/api/v1/uploads/{filename}"
    return urls


def seed_database():
    app = create_app("development")
    image_urls = _ensure_product_image_assets()

    with app.app_context():
        print("Ensuring tables and schema columns exist...")
        db.create_all()

        # Ensure image_url column exists on existing SQLite DBs
        inspector = inspect(db.engine)
        product_cols = [col["name"] for col in inspector.get_columns("products")]
        if "image_url" not in product_cols:
            db.session.execute(text("ALTER TABLE products ADD COLUMN image_url TEXT"))
            db.session.commit()
            print("Added missing image_url column to products table.")

        # 1. Admin
        admin = UserModel.query.filter_by(email="admin@voltlabs.com").first()
        if not admin:
            admin = UserModel(
                email="admin@voltlabs.com",
                password_hash=AuthService.hash_password("AdminSecret123!"),
                full_name="System Administrator",
                role="admin",
                is_active=True,
            )
            db.session.add(admin)
            db.session.flush()
            print("Admin created: admin@voltlabs.com")

        # 2. Approved Supplier
        supplier_user = UserModel.query.filter_by(email="supplier@voltlabs.com").first()
        if not supplier_user:
            supplier_user = UserModel(
                email="supplier@voltlabs.com",
                password_hash=AuthService.hash_password("SupplierPass123!"),
                full_name="Volt Components Supplier",
                role="supplier",
                is_active=True,
            )
            db.session.add(supplier_user)
            db.session.flush()

            supplier_profile = SupplierProfileModel(
                user_id=supplier_user.id,
                company_name="Volt Electronics Supply Co.",
                tax_id="GSTIN29ABCDE1234F1Z5",
                status="approved",
                approved_by=admin.id,
            )
            db.session.add(supplier_profile)
            db.session.flush()
            print("Supplier created: supplier@voltlabs.com")
        else:
            supplier_profile = supplier_user.supplier_profile

        # 3. Customer
        customer = UserModel.query.filter_by(email="customer@example.com").first()
        if not customer:
            customer = UserModel(
                email="customer@example.com",
                password_hash=AuthService.hash_password("CustomerPass123!"),
                full_name="Aarav Sharma",
                role="customer",
                is_active=True,
            )
            db.session.add(customer)
            db.session.flush()
            print("Customer created: customer@example.com / CustomerPass123!")

        # 4. Categories
        cat_dev = CategoryModel.query.filter_by(slug="development-boards").first()
        if not cat_dev:
            cat_dev = CategoryModel(
                name="Development Boards",
                slug="development-boards",
                description="Microcontroller boards and single board computers",
            )
            db.session.add(cat_dev)

        cat_sensors = CategoryModel.query.filter_by(slug="sensors-modules").first()
        if not cat_sensors:
            cat_sensors = CategoryModel(
                name="Sensors & Modules",
                slug="sensors-modules",
                description="Sensors, display modules, and wireless transceivers",
            )
            db.session.add(cat_sensors)

        cat_power = CategoryModel.query.filter_by(slug="power-regulators").first()
        if not cat_power:
            cat_power = CategoryModel(
                name="Power & Regulators",
                slug="power-regulators",
                description="Voltage regulators, buck converters, and power supplies",
            )
            db.session.add(cat_power)

        db.session.flush()

        # 5. Products
        p_esp32 = ProductModel.query.filter_by(title="ESP32-WROOM-32D Development Board").first()
        if not p_esp32:
            p_esp32 = ProductModel(
                supplier_id=supplier_profile.id,
                category_id=cat_dev.id,
                title="ESP32-WROOM-32D Development Board",
                description="Dual-core Wi-Fi & Bluetooth microcontroller module with CP2102 USB-TTL interface. Perfect for IoT, smart home automation, and robotics.",
                image_url=image_urls["esp32_board.svg"],
                unit_price_paise=20000,
                stock_quantity=50,
                is_active=True,
                is_deleted=False,
            )
            db.session.add(p_esp32)
            db.session.flush()
            db.session.add(
                PriceHistoryModel(
                    product_id=p_esp32.id,
                    changed_by=supplier_user.id,
                    old_price_paise=0,
                    new_price_paise=20000,
                )
            )
        elif not p_esp32.image_url:
            p_esp32.image_url = image_urls["esp32_board.svg"]

        p_pico = ProductModel.query.filter_by(title="Raspberry Pi Pico H").first()
        if not p_pico:
            p_pico = ProductModel(
                supplier_id=supplier_profile.id,
                category_id=cat_dev.id,
                title="Raspberry Pi Pico H",
                description="RP2040 dual ARM Cortex-M0+ microcontroller with pre-soldered pin headers and SWD debug port.",
                image_url=image_urls["pico_board.svg"],
                unit_price_paise=45000,
                stock_quantity=30,
                is_active=True,
                is_deleted=False,
            )
            db.session.add(p_pico)
            db.session.flush()
            db.session.add(
                PriceHistoryModel(
                    product_id=p_pico.id,
                    changed_by=supplier_user.id,
                    old_price_paise=0,
                    new_price_paise=45000,
                )
            )
        elif not p_pico.image_url:
            p_pico.image_url = image_urls["pico_board.svg"]

        p_oled = ProductModel.query.filter_by(title="0.96 inch I2C OLED Display Module").first()
        if not p_oled:
            p_oled = ProductModel(
                supplier_id=supplier_profile.id,
                category_id=cat_sensors.id,
                title="0.96 inch I2C OLED Display Module",
                description="128x64 pixels blue monochrome OLED screen module with SSD1306 driver chip and I2C interface.",
                image_url=image_urls["oled_display.svg"],
                unit_price_paise=18000,
                stock_quantity=40,
                is_active=True,
                is_deleted=False,
            )
            db.session.add(p_oled)
        elif not p_oled.image_url:
            p_oled.image_url = image_urls["oled_display.svg"]

        p_buck = ProductModel.query.filter_by(title="LM2596 DC-DC Step-Down Buck Converter").first()
        if not p_buck:
            p_buck = ProductModel(
                supplier_id=supplier_profile.id,
                category_id=cat_power.id,
                title="LM2596 DC-DC Step-Down Buck Converter",
                description="Adjustable high-efficiency 3A step-down voltage regulator module (4.5V-40V input to 1.25V-35V output).",
                image_url=image_urls["buck_converter.svg"],
                unit_price_paise=12500,
                stock_quantity=60,
                is_active=True,
                is_deleted=False,
            )
            db.session.add(p_buck)

        db.session.commit()
        print("Database seeded successfully with product images!")


if __name__ == "__main__":
    seed_database()
