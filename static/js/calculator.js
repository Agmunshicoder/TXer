// Tax Calculator JavaScript functionality

document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('taxForm');
    const countrySelect = document.getElementById('country');
    const currencySymbol = document.getElementById('currency-symbol');
    const incomeInput = document.getElementById('income');
    const submitButton = form.querySelector('button[type="submit"]');

    // Currency mapping
    const currencyMap = {
        'india': '₹',
        'saudi': 'SAR',
        'usa': '$',
        'uk': '£',
        'canada': 'C$',
        'australia': 'A$',
        'germany': '€',
        'uae': 'AED'
    };

    // Update currency symbol when country changes
    countrySelect.addEventListener('change', function() {
        const selectedCountry = this.value;
        const saudiDependencies = document.getElementById('saudi-dependencies');
        
        // Update currency symbol
        if (currencyMap[selectedCountry]) {
            currencySymbol.textContent = currencyMap[selectedCountry];
        } else {
            currencySymbol.textContent = '₹';
        }
        
        // Show/hide Saudi Arabia dependency fields
        if (selectedCountry === 'saudi') {
            saudiDependencies.style.display = 'block';
        } else {
            saudiDependencies.style.display = 'none';
        }
        
        // Update placeholder text based on country
        const placeholders = {
            'india': 'Enter your annual income in INR',
            'saudi': 'Enter your annual income in SAR',
            'usa': 'Enter your annual income in USD',
            'uk': 'Enter your annual income in GBP',
            'canada': 'Enter your annual income in CAD',
            'australia': 'Enter your annual income in AUD',
            'germany': 'Enter your annual income in EUR',
            'uae': 'Enter your annual income in AED'
        };
        
        incomeInput.placeholder = placeholders[selectedCountry] || 'Enter your annual income';
    });

    // Form validation
    form.addEventListener('submit', function(e) {
        let isValid = true;
        
        // Reset previous validation states
        incomeInput.classList.remove('is-valid', 'is-invalid');
        countrySelect.classList.remove('is-valid', 'is-invalid');
        
        // Validate income
        const income = parseFloat(incomeInput.value);
        if (!incomeInput.value.trim() || isNaN(income) || income < 0) {
            incomeInput.classList.add('is-invalid');
            showError('Please enter a valid income amount');
            isValid = false;
        } else if (income > 100000000) {
            incomeInput.classList.add('is-invalid');
            showError('Income amount is too large');
            isValid = false;
        } else {
            incomeInput.classList.add('is-valid');
        }
        
        // Validate country
        if (!countrySelect.value) {
            countrySelect.classList.add('is-invalid');
            showError('Please select a country');
            isValid = false;
        } else {
            countrySelect.classList.add('is-valid');
        }
        
        if (!isValid) {
            e.preventDefault();
            return false;
        }
        
        // Show loading state
        showLoading();
    });

    // Input formatting for income
    incomeInput.addEventListener('input', function() {
        // Remove any non-numeric characters except decimal point
        let value = this.value.replace(/[^\d.]/g, '');
        
        // Ensure only one decimal point
        const parts = value.split('.');
        if (parts.length > 2) {
            value = parts[0] + '.' + parts.slice(1).join('');
        }
        
        // Limit decimal places to 2
        if (parts[1] && parts[1].length > 2) {
            value = parts[0] + '.' + parts[1].substring(0, 2);
        }
        
        this.value = value;
        
        // Clear validation state on input
        this.classList.remove('is-valid', 'is-invalid');
    });

    // Clear validation state on country change
    countrySelect.addEventListener('change', function() {
        this.classList.remove('is-valid', 'is-invalid');
    });

    // Initialize currency symbol and dependency fields on page load
    if (countrySelect.value) {
        const selectedCountry = countrySelect.value;
        const saudiDependencies = document.getElementById('saudi-dependencies');
        
        if (currencyMap[selectedCountry]) {
            currencySymbol.textContent = currencyMap[selectedCountry];
        }
        
        // Show Saudi dependency fields if Saudi is selected
        if (selectedCountry === 'saudi') {
            saudiDependencies.style.display = 'block';
        }
    }
});

// Utility functions
function showError(message) {
    // Create or update error alert
    let existingAlert = document.querySelector('.alert-danger');
    if (existingAlert) {
        existingAlert.remove();
    }
    
    const alertDiv = document.createElement('div');
    alertDiv.className = 'alert alert-danger alert-dismissible fade show';
    alertDiv.innerHTML = `
        <i class="fas fa-exclamation-triangle me-2"></i>
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    const container = document.querySelector('.container');
    const firstCard = container.querySelector('.row');
    container.insertBefore(alertDiv, firstCard);
    
    // Auto-dismiss after 5 seconds
    setTimeout(() => {
        if (alertDiv.parentNode) {
            alertDiv.remove();
        }
    }, 5000);
}

function showLoading() {
    const submitButton = document.querySelector('button[type="submit"]');
    if (submitButton) {
        submitButton.classList.add('loading');
        submitButton.disabled = true;
        
        // Re-enable after 10 seconds as fallback
        setTimeout(() => {
            submitButton.classList.remove('loading');
            submitButton.disabled = false;
        }, 10000);
    }
}

function calculateAgain() {
    // Clear form and scroll to top
    const form = document.getElementById('taxForm');
    const inputs = form.querySelectorAll('.form-control, .form-select');
    
    inputs.forEach(input => {
        input.classList.remove('is-valid', 'is-invalid');
    });
    
    // Scroll to form
    form.scrollIntoView({ behavior: 'smooth', block: 'start' });
    
    // Focus on income input
    document.getElementById('income').focus();
}

// Keyboard shortcuts
document.addEventListener('keydown', function(e) {
    // Ctrl+Enter or Cmd+Enter to submit form
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
        const form = document.getElementById('taxForm');
        if (form) {
            form.dispatchEvent(new Event('submit', { cancelable: true }));
        }
    }
    
    // Escape to clear form
    if (e.key === 'Escape') {
        const form = document.getElementById('taxForm');
        if (form) {
            form.reset();
            const inputs = form.querySelectorAll('.form-control, .form-select');
            inputs.forEach(input => {
                input.classList.remove('is-valid', 'is-invalid');
            });
        }
    }
});

// Format numbers for better readability
function formatNumber(num) {
    return new Intl.NumberFormat('en-IN').format(num);
}

// Copy result to clipboard functionality
function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(function() {
        showSuccess('Results copied to clipboard');
    }).catch(function() {
        // Fallback for older browsers
        const textArea = document.createElement('textarea');
        textArea.value = text;
        document.body.appendChild(textArea);
        textArea.select();
        try {
            document.execCommand('copy');
            showSuccess('Results copied to clipboard');
        } catch (err) {
            showError('Failed to copy to clipboard');
        }
        document.body.removeChild(textArea);
    });
}

function showSuccess(message) {
    const alertDiv = document.createElement('div');
    alertDiv.className = 'alert alert-success alert-dismissible fade show';
    alertDiv.innerHTML = `
        <i class="fas fa-check-circle me-2"></i>
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    const container = document.querySelector('.container');
    const firstCard = container.querySelector('.row');
    container.insertBefore(alertDiv, firstCard);
    
    // Auto-dismiss after 3 seconds
    setTimeout(() => {
        if (alertDiv.parentNode) {
            alertDiv.remove();
        }
    }, 3000);
}
