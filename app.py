import os
import stripe

from dotenv import load_dotenv
from flask import Flask, request, render_template, jsonify

load_dotenv()

stripe.api_key = os.getenv('STRIPE_SECRET_KEY')

PRODUCTS = {
  '1': {
    'title': 'The Art of Doing Science and Engineering',
    'amount': 2300,
  },
  '2': {
    'title': 'The Making of Prince of Persia: Journals 1985-1993',
    'amount': 2500,
  },
  '3': {
    'title': 'Working in Public: The Making and Maintenance of Open Source',
    'amount': 2800,
  },
}

app = Flask(__name__,
  static_url_path='',
  template_folder=os.path.join(os.path.dirname(os.path.abspath(__file__)), "views"),
  static_folder=os.path.join(os.path.dirname(os.path.abspath(__file__)), "public"))

# Home route
@app.route('/', methods=['GET'])
def index():
  return render_template('index.html')

# Checkout route
@app.route('/checkout', methods=['GET'])
def checkout():
  item_id = request.args.get('item')
  product = PRODUCTS.get(item_id)

  if not product:
    return render_template('checkout.html', error='No item selected')

  return render_template('checkout.html', item_id=item_id, title=product['title'], amount=product['amount'], publishable_key=os.getenv('STRIPE_PUBLISHABLE_KEY'))

@app.route('/create-payment', methods=['POST'])
def create_payment():
  data = request.get_json() or {}
  item_id = data.get('item')
  product = PRODUCTS.get(item_id)

  if not product:
    return jsonify({'error': 'Invalid item'}), 400
  try:
    intent = stripe.PaymentIntent.create(
      amount=product['amount'],
      currency='usd',
      automatic_payment_methods={'enabled': True},
      description=product['title'],
      metadata={
        'item_id': item_id,
        'item_title': product['title'],
      },
    )
    return jsonify({'clientSecret': intent.client_secret})

  except stripe.StripeError as e:
    return jsonify({'error': str(e)}), 400

# Success route
@app.route('/success', methods=['GET'])
def success():
  payment_intent_id = request.args.get('payment_intent')

  if not payment_intent_id or not payment_intent_id.startswith('pi_'):
    return render_template('success.html', error='Invalid payment intent ID.')
  
  try:
    intent = stripe.PaymentIntent.retrieve(payment_intent_id)
  except stripe.StripeError as e:
    return render_template('success.html', error=str(e))
  
  return render_template(
    'success.html',
    payment_intent_id=intent.id,
    amount=intent.amount,
    currency=intent.currency.upper(),
    status=intent.status,
    item_title=intent.metadata.to_dict().get('item_title') if intent.metadata else None,
  )

if __name__ == '__main__':
  app.run(port=5000, host='0.0.0.0', debug=True)