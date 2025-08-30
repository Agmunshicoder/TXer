from datetime import datetime
from extensions import db

class TaxCalculation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    country = db.Column(db.String(50), nullable=False)
    annual_income = db.Column(db.Float, nullable=False)
    total_tax = db.Column(db.Float, nullable=False)
    effective_rate = db.Column(db.Float, nullable=False)
    net_income = db.Column(db.Float, nullable=False)
    currency = db.Column(db.String(10), nullable=False)
    
    # Saudi Arabia specific fields
    dependents_count = db.Column(db.Integer, default=0)
    spouse_working = db.Column(db.Boolean, default=False)
    dependency_tax = db.Column(db.Float, default=0)
    
    # Calculation metadata
    calculation_year = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user_session = db.Column(db.String(100))  # Simple session tracking
    
    def __init__(self, **kwargs):
        super(TaxCalculation, self).__init__(**kwargs)
    
    def __repr__(self):
        return f'<TaxCalculation {self.country}: {self.currency} {self.annual_income}>'

class TaxSlab(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    calculation_id = db.Column(db.Integer, db.ForeignKey('tax_calculation.id'), nullable=False)
    range_text = db.Column(db.String(100), nullable=False)
    rate_text = db.Column(db.String(50), nullable=False)
    taxable_amount = db.Column(db.Float, nullable=False)
    tax_amount = db.Column(db.Float, nullable=False)
    
    calculation = db.relationship('TaxCalculation', backref=db.backref('slabs', lazy=True))
    
    def __init__(self, **kwargs):
        super(TaxSlab, self).__init__(**kwargs)