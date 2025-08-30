import os
import logging
from flask import Flask, render_template, request, flash, jsonify, session
from flask_sqlalchemy import SQLAlchemy

from werkzeug.middleware.proxy_fix import ProxyFix
import uuid
from datetime import datetime
from extensions import db
# Configure logging
logging.basicConfig(level=logging.DEBUG)

# class Base(DeclarativeBase):
#     pass

# db = SQLAlchemy(model_class=Base)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key-change-in-production")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Configure the database
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///local.db"
# app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
#     "pool_recycle": 300,
#     "pool_pre_ping": True,
# }
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///local.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)

with app.app_context():
    from models import TaxCalculation, TaxSlab
    db.create_all()

class TaxCalculator:
    """Tax calculation engine for different countries"""
    
    @staticmethod
    def calculate_india_tax(income):
        """
        Calculate Indian income tax based on old regime for FY 2024-25
        Returns detailed breakdown of tax calculation
        """
        if income <= 0:
            return {
                'total_tax': 0,
                'effective_rate': 0,
                'breakdown': [],
                'net_income': income,
                'currency': '₹'
            }
        
        breakdown = []
        total_tax = 0
        
        # Tax slabs for old regime (simplified for demonstration)
        slabs = [
            (250000, 0, "No tax"),
            (500000, 0.05, "5%"),
            (1000000, 0.20, "20%"),
            (float('inf'), 0.30, "30%")
        ]
        
        remaining_income = income
        previous_limit = 0
        
        for limit, rate, description in slabs:
            if remaining_income <= 0:
                break
                
            if previous_limit >= income:
                break
                
            taxable_in_slab = min(remaining_income, limit - previous_limit)
            
            if taxable_in_slab > 0 and rate > 0:
                tax_in_slab = taxable_in_slab * rate
                total_tax += tax_in_slab
                breakdown.append({
                    'range': f"₹{previous_limit:,.0f} - ₹{min(income, limit):,.0f}",
                    'rate': description,
                    'taxable_amount': taxable_in_slab,
                    'tax_amount': tax_in_slab
                })
            elif taxable_in_slab > 0:
                breakdown.append({
                    'range': f"₹{previous_limit:,.0f} - ₹{min(income, limit):,.0f}",
                    'rate': description,
                    'taxable_amount': taxable_in_slab,
                    'tax_amount': 0
                })
            
            remaining_income -= taxable_in_slab
            previous_limit = limit
        
        # Add 4% Health and Education Cess on tax amount > ₹0
        cess = 0
        if total_tax > 0:
            cess = total_tax * 0.04
            total_tax += cess
        
        effective_rate = (total_tax / income * 100) if income > 0 else 0
        net_income = income - total_tax
        
        return {
            'total_tax': total_tax,
            'cess': cess,
            'effective_rate': effective_rate,
            'breakdown': breakdown,
            'net_income': net_income,
            'currency': '₹'
        }
    
    @staticmethod
    def calculate_saudi_tax(income, dependents_count=0, spouse_working=False):
        """
        Saudi Arabia dependency tax calculation for expats
        - No personal income tax for individuals
        - Dependency tax for expats: SAR 100/month per dependent
        - Additional SAR 100/month if spouse is not working
        """
        # Base calculation - no personal income tax
        breakdown = [{
            'range': f"SAR 0 - SAR {income:,.0f}",
            'rate': "0% (No personal income tax)",
            'taxable_amount': income,
            'tax_amount': 0
        }]
        
        # Dependency tax calculation
        dependency_tax = 0
        dependency_details = []
        
        if dependents_count > 0:
            # SAR 100 per month per dependent
            monthly_dependent_tax = dependents_count * 100
            annual_dependent_tax = monthly_dependent_tax * 12
            dependency_tax += annual_dependent_tax
            
            dependency_details.append({
                'type': f'Dependents ({dependents_count})',
                'monthly': monthly_dependent_tax,
                'annual': annual_dependent_tax
            })
        
        if not spouse_working and dependents_count > 0:
            # Additional SAR 100/month if spouse is not working
            monthly_spouse_tax = 100
            annual_spouse_tax = monthly_spouse_tax * 12
            dependency_tax += annual_spouse_tax
            
            dependency_details.append({
                'type': 'Non-working spouse',
                'monthly': monthly_spouse_tax,
                'annual': annual_spouse_tax
            })
        
        total_tax = dependency_tax
        effective_rate = (total_tax / income * 100) if income > 0 else 0
        net_income = income - total_tax
        
        result = {
            'total_tax': total_tax,
            'dependency_tax': dependency_tax,
            'effective_rate': effective_rate,
            'breakdown': breakdown,
            'dependency_breakdown': dependency_details,
            'net_income': net_income,
            'currency': 'SAR',
            'note': "Saudi Arabia has no personal income tax but charges dependency tax for expats.",
            'dependents_count': dependents_count,
            'spouse_working': spouse_working
        }
        
        return result

    @staticmethod
    def calculate_usa_tax(income):
        """US Federal Income Tax calculation (2024 tax year, single filer)"""
        breakdown = []
        total_tax = 0
        
        # 2024 tax brackets for single filers
        brackets = [
            (11000, 0.10, "10%"),
            (44725, 0.12, "12%"),
            (95375, 0.22, "22%"),
            (182050, 0.24, "24%"),
            (231250, 0.32, "32%"),
            (578125, 0.35, "35%"),
            (float('inf'), 0.37, "37%")
        ]
        
        remaining_income = income
        previous_limit = 0
        
        for limit, rate, description in brackets:
            if remaining_income <= 0:
                break
            
            taxable_in_bracket = min(remaining_income, limit - previous_limit)
            if taxable_in_bracket > 0:
                tax_in_bracket = taxable_in_bracket * rate
                total_tax += tax_in_bracket
                breakdown.append({
                    'range': f"${previous_limit:,.0f} - ${min(income, limit):,.0f}",
                    'rate': description,
                    'taxable_amount': taxable_in_bracket,
                    'tax_amount': tax_in_bracket
                })
            
            remaining_income -= taxable_in_bracket
            previous_limit = limit
        
        effective_rate = (total_tax / income * 100) if income > 0 else 0
        net_income = income - total_tax
        
        return {
            'total_tax': total_tax,
            'effective_rate': effective_rate,
            'breakdown': breakdown,
            'net_income': net_income,
            'currency': '$',
            'note': "US Federal taxes only. State taxes not included."
        }

    @staticmethod
    def calculate_uk_tax(income):
        """UK Income Tax calculation (2024-25 tax year)"""
        breakdown = []
        total_tax = 0
        
        # Convert to GBP (assuming input is in GBP)
        # UK tax bands for 2024-25
        personal_allowance = 12570
        
        if income <= personal_allowance:
            breakdown.append({
                'range': f"£0 - £{income:,.0f}",
                'rate': "0% (Personal Allowance)",
                'taxable_amount': income,
                'tax_amount': 0
            })
        else:
            taxable_income = income - personal_allowance
            
            bands = [
                (37700, 0.20, "20% (Basic Rate)"),
                (125140 - personal_allowance, 0.40, "40% (Higher Rate)"),
                (float('inf'), 0.45, "45% (Additional Rate)")
            ]
            
            remaining_income = taxable_income
            previous_limit = 0
            
            # Personal allowance
            breakdown.append({
                'range': f"£0 - £{personal_allowance:,.0f}",
                'rate': "0% (Personal Allowance)",
                'taxable_amount': personal_allowance,
                'tax_amount': 0
            })
            
            for limit, rate, description in bands:
                if remaining_income <= 0:
                    break
                
                taxable_in_band = min(remaining_income, limit - previous_limit)
                if taxable_in_band > 0:
                    tax_in_band = taxable_in_band * rate
                    total_tax += tax_in_band
                    breakdown.append({
                        'range': f"£{personal_allowance + previous_limit:,.0f} - £{min(income, personal_allowance + limit):,.0f}",
                        'rate': description,
                        'taxable_amount': taxable_in_band,
                        'tax_amount': tax_in_band
                    })
                
                remaining_income -= taxable_in_band
                previous_limit = limit
        
        effective_rate = (total_tax / income * 100) if income > 0 else 0
        net_income = income - total_tax
        
        return {
            'total_tax': total_tax,
            'effective_rate': effective_rate,
            'breakdown': breakdown,
            'net_income': net_income,
            'currency': '£'
        }

    @staticmethod
    def calculate_canada_tax(income):
        """Canada Federal Income Tax calculation (2024 tax year)"""
        breakdown = []
        total_tax = 0
        
        # 2024 federal tax brackets
        brackets = [
            (53359, 0.15, "15%"),
            (106717, 0.205, "20.5%"),
            (165430, 0.26, "26%"),
            (235675, 0.295, "29.5%"),
            (float('inf'), 0.33, "33%")
        ]
        
        remaining_income = income
        previous_limit = 0
        
        for limit, rate, description in brackets:
            if remaining_income <= 0:
                break
            
            taxable_in_bracket = min(remaining_income, limit - previous_limit)
            if taxable_in_bracket > 0:
                tax_in_bracket = taxable_in_bracket * rate
                total_tax += tax_in_bracket
                breakdown.append({
                    'range': f"C${previous_limit:,.0f} - C${min(income, limit):,.0f}",
                    'rate': description,
                    'taxable_amount': taxable_in_bracket,
                    'tax_amount': tax_in_bracket
                })
            
            remaining_income -= taxable_in_bracket
            previous_limit = limit
        
        effective_rate = (total_tax / income * 100) if income > 0 else 0
        net_income = income - total_tax
        
        return {
            'total_tax': total_tax,
            'effective_rate': effective_rate,
            'breakdown': breakdown,
            'net_income': net_income,
            'currency': 'C$',
            'note': "Federal taxes only. Provincial taxes not included."
        }

    @staticmethod
    def calculate_australia_tax(income):
        """Australia Income Tax calculation (2024-25 tax year)"""
        breakdown = []
        total_tax = 0
        
        # Australian tax brackets for 2024-25
        brackets = [
            (18200, 0, "Tax-free threshold"),
            (45000, 0.19, "19%"),
            (120000, 0.325, "32.5%"),
            (180000, 0.37, "37%"),
            (float('inf'), 0.45, "45%")
        ]
        
        remaining_income = income
        previous_limit = 0
        
        for limit, rate, description in brackets:
            if remaining_income <= 0:
                break
            
            taxable_in_bracket = min(remaining_income, limit - previous_limit)
            if taxable_in_bracket > 0:
                tax_in_bracket = taxable_in_bracket * rate
                total_tax += tax_in_bracket
                breakdown.append({
                    'range': f"A${previous_limit:,.0f} - A${min(income, limit):,.0f}",
                    'rate': description,
                    'taxable_amount': taxable_in_bracket,
                    'tax_amount': tax_in_bracket
                })
            
            remaining_income -= taxable_in_bracket
            previous_limit = limit
        
        # Medicare Levy (2% for most taxpayers)
        medicare_levy = 0
        if income > 23226:  # Medicare levy threshold for 2024-25
            medicare_levy = income * 0.02
            total_tax += medicare_levy
        
        effective_rate = (total_tax / income * 100) if income > 0 else 0
        net_income = income - total_tax
        
        return {
            'total_tax': total_tax,
            'medicare_levy': medicare_levy,
            'effective_rate': effective_rate,
            'breakdown': breakdown,
            'net_income': net_income,
            'currency': 'A$'
        }

    @staticmethod
    def calculate_germany_tax(income):
        """Germany Income Tax calculation (2024 tax year)"""
        breakdown = []
        total_tax = 0
        
        # German tax calculation is complex with a formula
        # Simplified progressive rates for 2024
        if income <= 10908:
            tax_rate = 0
            description = "0% (Basic allowance)"
        elif income <= 62810:
            # Progressive zone with formula (simplified to average rates)
            tax_rate = 0.14 + (income - 10908) / (62810 - 10908) * (0.42 - 0.14)
            description = f"{tax_rate*100:.1f}% (Progressive zone)"
        elif income <= 277826:
            tax_rate = 0.42
            description = "42% (Higher rate)"
        else:
            tax_rate = 0.45
            description = "45% (Top rate)"
        
        if income > 10908:
            taxable_income = income - 10908
            total_tax = taxable_income * tax_rate
            
            breakdown.append({
                'range': f"€0 - €10,908",
                'rate': "0% (Basic allowance)",
                'taxable_amount': min(income, 10908),
                'tax_amount': 0
            })
            
            if income > 10908:
                breakdown.append({
                    'range': f"€10,908 - €{income:,.0f}",
                    'rate': description,
                    'taxable_amount': taxable_income,
                    'tax_amount': total_tax
                })
        else:
            breakdown.append({
                'range': f"€0 - €{income:,.0f}",
                'rate': "0% (Basic allowance)",
                'taxable_amount': income,
                'tax_amount': 0
            })
        
        # Solidarity surcharge (5.5% of income tax if tax > €972)
        solidarity_surcharge = 0
        if total_tax > 972:
            solidarity_surcharge = total_tax * 0.055
            total_tax += solidarity_surcharge
        
        effective_rate = (total_tax / income * 100) if income > 0 else 0
        net_income = income - total_tax
        
        return {
            'total_tax': total_tax,
            'solidarity_surcharge': solidarity_surcharge,
            'effective_rate': effective_rate,
            'breakdown': breakdown,
            'net_income': net_income,
            'currency': '€'
        }

    @staticmethod
    def calculate_uae_tax(income):
        """UAE Income Tax calculation - No personal income tax"""
        return {
            'total_tax': 0,
            'effective_rate': 0,
            'breakdown': [{
                'range': f"AED 0 - AED {income:,.0f}",
                'rate': "0% (No personal income tax)",
                'taxable_amount': income,
                'tax_amount': 0
            }],
            'net_income': income,
            'currency': 'AED',
            'note': "UAE has no personal income tax for individuals."
        }

def validate_income(income_str):
    """Validate and convert income input"""
    try:
        income = float(income_str)
        if income < 0:
            return None, "Income cannot be negative"
        if income > 100000000:  # 100 million limit
            return None, "Income amount is too large"
        return income, None
    except (ValueError, TypeError):
        return None, "Please enter a valid number"

def get_user_session():
    """Get or create a user session ID"""
    if 'user_id' not in session:
        session['user_id'] = str(uuid.uuid4())
    return session['user_id']

def save_calculation(result, income, country, year, dependents_count=0, spouse_working=False):
    """Save tax calculation to database"""
    try:
        user_session = get_user_session()
        
        calculation = TaxCalculation(
            country=country,
            annual_income=income,
            total_tax=result['total_tax'],
            effective_rate=result['effective_rate'],
            net_income=result['net_income'],
            currency=result['currency'],
            dependents_count=dependents_count,
            spouse_working=spouse_working,
            dependency_tax=result.get('dependency_tax', 0),
            calculation_year=year,
            user_session=user_session
        )
        
        db.session.add(calculation)
        db.session.commit()
        
        # Save breakdown details
        for slab_data in result.get('breakdown', []):
            slab = TaxSlab(
                calculation_id=calculation.id,
                range_text=slab_data.get('range', ''),
                rate_text=slab_data.get('rate', ''),
                taxable_amount=slab_data.get('taxable_amount', 0),
                tax_amount=slab_data.get('tax_amount', 0)
            )
            db.session.add(slab)
        
        db.session.commit()
        return calculation.id
        
    except Exception as e:
        app.logger.error(f"Error saving calculation: {str(e)}")
        db.session.rollback()
        return None

@app.route("/", methods=["GET", "POST"])
def home():
    if request.method == "POST":
        # Get form data
        income_str = request.form.get("income", "").strip()
        country = request.form.get("country", "").strip()
        calculation_year = int(request.form.get("year", datetime.now().year))
        
        # Saudi Arabia specific inputs
        dependents_count = int(request.form.get("dependents_count", 0))
        spouse_working = request.form.get("spouse_working") == "true"
        
        # Validate inputs
        if not income_str:
            flash("Please enter your annual income", "error")
            return render_template("index.html")
        
        if not country:
            flash("Please select a country", "error")
            return render_template("index.html")
        
        # Validate income
        income, error = validate_income(income_str)
        if error:
            flash(error, "error")
            return render_template("index.html")
        
        # Country mapping
        country_info = {
            "india": {"name": "India", "flag": "🇮🇳", "calculator": TaxCalculator.calculate_india_tax},
            "saudi": {"name": "Saudi Arabia", "flag": "🇸🇦", "calculator": TaxCalculator.calculate_saudi_tax},
            "usa": {"name": "United States", "flag": "🇺🇸", "calculator": TaxCalculator.calculate_usa_tax},
            "uk": {"name": "United Kingdom", "flag": "🇬🇧", "calculator": TaxCalculator.calculate_uk_tax},
            "canada": {"name": "Canada", "flag": "🇨🇦", "calculator": TaxCalculator.calculate_canada_tax},
            "australia": {"name": "Australia", "flag": "🇦🇺", "calculator": TaxCalculator.calculate_australia_tax},
            "germany": {"name": "Germany", "flag": "🇩🇪", "calculator": TaxCalculator.calculate_germany_tax},
            "uae": {"name": "United Arab Emirates", "flag": "🇦🇪", "calculator": TaxCalculator.calculate_uae_tax}
        }
        
        # Calculate tax based on country
        try:
            if country not in country_info:
                flash("Selected country is not supported", "error")
                return render_template("index.html")
            
            info = country_info[country]
            
            # Special handling for Saudi Arabia with dependencies
            if country == "saudi":
                result = info["calculator"](income, dependents_count, spouse_working)
            else:
                result = info["calculator"](income)
            
            result['country'] = info["name"]
            result['country_flag'] = info["flag"]
            result['original_income'] = income
            result['calculation_year'] = calculation_year
            
            # Save to database
            calculation_id = save_calculation(result, income, country, calculation_year, dependents_count, spouse_working)
            result['calculation_id'] = calculation_id
            
            return render_template("index.html", 
                                 result=result, 
                                 income=income_str, 
                                 selected_country=country,
                                 dependents_count=dependents_count,
                                 spouse_working=spouse_working,
                                 calculation_year=calculation_year)
            
        except Exception as e:
            app.logger.error(f"Tax calculation error: {str(e)}")
            flash("An error occurred during calculation. Please try again.", "error")
            return render_template("index.html")
    
    return render_template("index.html")

@app.route("/api/calculate", methods=["POST"])
def api_calculate():
    """API endpoint for tax calculation"""
    try:
        data = request.get_json()
        income = data.get('income')
        country = data.get('country')
        
        # Validate inputs
        if not income or not country:
            return jsonify({'error': 'Income and country are required'}), 400
        
        income, error = validate_income(income)
        if error:
            return jsonify({'error': error}), 400
        
        # Calculate tax
        if country == "india":
            result = TaxCalculator.calculate_india_tax(income)
        elif country == "saudi":
            result = TaxCalculator.calculate_saudi_tax(income)
        else:
            return jsonify({'error': 'Country not supported'}), 400
        
        return jsonify(result)
        
    except Exception as e:
        app.logger.error(f"API calculation error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route("/analytics")
def analytics():
    """Year-over-year tax analysis with graphs"""
    try:
        user_session = get_user_session()
        
        # Get all calculations for this user, grouped by country and year
        calculations = TaxCalculation.query.filter_by(user_session=user_session).order_by(
            TaxCalculation.country, TaxCalculation.calculation_year
        ).all()
        
        # Organize data for charts
        country_data = {}
        for calc in calculations:
            if calc.country not in country_data:
                country_data[calc.country] = {
                    'years': [],
                    'total_tax': [],
                    'dependency_tax': [],
                    'effective_rate': [],
                    'income': [],
                    'net_income': []
                }
            
            country_data[calc.country]['years'].append(calc.calculation_year)
            country_data[calc.country]['total_tax'].append(calc.total_tax)
            country_data[calc.country]['dependency_tax'].append(calc.dependency_tax)
            country_data[calc.country]['effective_rate'].append(calc.effective_rate)
            country_data[calc.country]['income'].append(calc.annual_income)
            country_data[calc.country]['net_income'].append(calc.net_income)
        
        return render_template("analytics.html", country_data=country_data, calculations=calculations)
        
    except Exception as e:
        app.logger.error(f"Analytics error: {str(e)}")
        flash("Error loading analytics data", "error")
        return render_template("analytics.html", country_data={}, calculations=[])

@app.errorhandler(404)
def not_found(error):
    return render_template("index.html"), 404

@app.errorhandler(500)
def internal_error(error):
    app.logger.error(f"Internal error: {str(error)}")
    flash("An internal error occurred. Please try again.", "error")
    return render_template("index.html"), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
