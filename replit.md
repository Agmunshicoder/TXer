# Overview

This is a multi-country tax calculation web application built with Flask that provides detailed income tax calculations for India and Saudi Arabia. The application features a responsive web interface with Bootstrap styling and allows users to input their annual income and select their country to receive comprehensive tax breakdowns including tax amounts, effective rates, and net income calculations.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Frontend Architecture
- **Framework**: Bootstrap 5 with dark theme for responsive UI design
- **Styling**: Custom CSS with Bootstrap overrides for enhanced visual appeal
- **JavaScript**: Vanilla JavaScript for form validation and dynamic currency symbol updates
- **Templates**: Jinja2 templating engine with Flask for server-side rendering
- **Icons**: Font Awesome integration for visual elements

## Backend Architecture
- **Framework**: Flask web framework with Python
- **Design Pattern**: Object-oriented design with a dedicated `TaxCalculator` class
- **Error Handling**: Flash messaging system for user feedback
- **Configuration**: Environment-based configuration for session secrets
- **Middleware**: ProxyFix middleware for proper header handling behind proxies

## Tax Calculation Engine
- **Modular Design**: Separate static methods for each country's tax calculations
- **India Tax Logic**: Implements old regime tax slabs with detailed breakdown structure
- **Extensible Structure**: Designed to easily add more countries (Saudi Arabia implementation appears to be in progress)
- **Return Format**: Standardized response structure with total tax, effective rate, breakdown details, net income, and currency information

## Application Structure
- **Entry Point**: `main.py` serves as the application entry point importing from `app.py`
- **Static Assets**: Organized CSS and JavaScript files in dedicated static directories
- **Templates**: HTML templates with proper Bootstrap integration and responsive design
- **Logging**: Configured debug-level logging for development and troubleshooting

# External Dependencies

## Frontend Libraries
- **Bootstrap 5**: CSS framework via CDN (replit-specific dark theme)
- **Font Awesome**: Icon library via CDN for UI enhancement

## Python Packages
- **Flask**: Core web framework for routing and templating
- **Werkzeug**: WSGI utilities including ProxyFix middleware

## Development Environment
- **Replit**: Cloud-based development environment with specific Bootstrap theme integration
- **Environment Variables**: Support for session secret configuration via environment variables

## Potential Database Integration
- The application currently operates without persistent storage but has a structure that could easily accommodate database integration for storing calculation history or user preferences