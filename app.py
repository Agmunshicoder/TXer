import os
import logging
from flask import Flask, render_template, request, flash, jsonify
from werkzeug.middleware.proxy_fix import ProxyFix

# Configure logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key-change-in-production")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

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
    def calculate_saudi_tax(income):
        """
        Saudi Arabia has no personal income tax
        """
        return {
            'total_tax': 0,
            'effective_rate': 0,
            'breakdown': [{
                'range': f"SAR 0 - SAR {income:,.0f}",
                'rate': "0% (No personal income tax)",
                'taxable_amount': income,
                'tax_amount': 0
            }],
            'net_income': income,
            'currency': 'SAR',
            'note': "Saudi Arabia does not impose personal income tax on individuals."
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

@app.route("/", methods=["GET", "POST"])
def home():
    if request.method == "POST":
        # Get form data
        income_str = request.form.get("income", "").strip()
        country = request.form.get("country", "").strip()
        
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
        
        # Calculate tax based on country
        try:
            if country == "india":
                result = TaxCalculator.calculate_india_tax(income)
                result['country'] = "India"
                result['country_flag'] = "🇮🇳"
            elif country == "saudi":
                result = TaxCalculator.calculate_saudi_tax(income)
                result['country'] = "Saudi Arabia"
                result['country_flag'] = "🇸🇦"
            else:
                flash("Selected country is not supported", "error")
                return render_template("index.html")
            
            result['original_income'] = income
            return render_template("index.html", result=result, income=income_str, selected_country=country)
            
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
