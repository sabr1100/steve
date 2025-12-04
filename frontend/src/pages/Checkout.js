import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { loadStripe } from '@stripe/stripe-js';
import { Elements, PaymentElement, useStripe, useElements } from '@stripe/react-stripe-js';
import { PayPalScriptProvider, PayPalButtons } from '@paypal/react-paypal-js';
import useRazorpay from 'react-razorpay';
import axios from 'axios';
import { Button } from '../components/ui/button';
import { Card } from '../components/ui/card';
import { RadioGroup, RadioGroupItem } from '../components/ui/radio-group';
import { Label } from '../components/ui/label';
import { useCart } from '../contexts/CartContext';
import { useAuth } from '../contexts/AuthContext';
import { API_URL, getAuthHeaders } from '../lib/utils';
import { toast } from 'sonner';

// Only load Stripe if key is available
const stripePromise = process.env.REACT_APP_STRIPE_PUBLISHABLE_KEY 
  ? loadStripe(process.env.REACT_APP_STRIPE_PUBLISHABLE_KEY)
  : null;

const StripeCheckoutForm = ({ clientSecret, amount, onSuccess }) => {
  const stripe = useStripe();
  const elements = useElements();
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!stripe || !elements) return;

    setLoading(true);
    try {
      const { error, paymentIntent } = await stripe.confirmPayment({
        elements,
        redirect: 'if_required',
      });

      if (error) {
        toast.error(error.message);
      } else if (paymentIntent?.status === 'succeeded') {
        onSuccess({ payment_id: paymentIntent.id, method: 'stripe' });
      }
    } catch (err) {
      toast.error('Payment failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6" data-testid="stripe-form">
      <PaymentElement />
      <Button
        type="submit"
        disabled={!stripe || loading}
        className="w-full rounded-full"
        size="lg"
        data-testid="stripe-submit"
      >
        {loading ? 'Processing...' : `Pay $${amount.toFixed(2)}`}
      </Button>
    </form>
  );
};

export const Checkout = () => {
  const navigate = useNavigate();
  const [paymentMethod, setPaymentMethod] = useState('stripe');
  const [clientSecret, setClientSecret] = useState('');
  const [loading, setLoading] = useState(false);
  const { cart, getCartTotal, clearCart } = useCart();
  const { user } = useAuth();
  const [Razorpay] = useRazorpay();

  React.useEffect(() => {
    if (paymentMethod === 'stripe') {
      createStripeIntent();
    }
  }, [paymentMethod]);

  const createStripeIntent = async () => {
    setLoading(true);
    try {
      const response = await axios.post(
        `${API_URL}/payments/stripe/create-intent`,
        { amount: getCartTotal() },
        { headers: getAuthHeaders() }
      );
      setClientSecret(response.data.clientSecret);
    } catch (error) {
      toast.error('Failed to initialize payment');
    } finally {
      setLoading(false);
    }
  };

  const handleRazorpayPayment = async () => {
    setLoading(true);
    try {
      const orderResponse = await axios.post(
        `${API_URL}/payments/razorpay/create-order`,
        { amount: getCartTotal() },
        { headers: getAuthHeaders() }
      );

      const options = {
        key: process.env.REACT_APP_RAZORPAY_KEY_ID,
        amount: Math.round(getCartTotal() * 100),
        currency: 'USD',
        name: 'Healer Marah',
        description: 'Order Payment',
        order_id: orderResponse.data.orderId,
        handler: (response) => {
          handlePaymentSuccess({ payment_id: response.razorpay_payment_id, method: 'razorpay' });
        },
        prefill: {
          email: user.email,
          name: user.name,
        },
      };

      const razorpayInstance = new Razorpay(options);
      razorpayInstance.open();
    } catch (error) {
      toast.error('Failed to initialize payment');
    } finally {
      setLoading(false);
    }
  };

  const handlePaymentSuccess = async (paymentData) => {
    try {
      const orderData = {
        items: cart.items,
        total_amount: getCartTotal(),
        payment_method: paymentData.method,
        payment_id: paymentData.payment_id,
      };

      await axios.post(`${API_URL}/orders`, orderData, {
        headers: getAuthHeaders(),
      });

      await clearCart();
      toast.success('Order placed successfully!');
      navigate('/dashboard?tab=orders');
    } catch (error) {
      toast.error('Failed to create order');
    }
  };

  if (cart.items.length === 0) {
    navigate('/cart');
    return null;
  }

  const stripeOptions = {
    clientSecret,
    appearance: { theme: 'stripe' },
  };

  return (
    <div className="min-h-screen py-12 px-6 lg:px-12 bg-gradient-to-br from-amber-50 via-yellow-50 to-lime-50" data-testid="checkout-page">
      <div className="max-w-4xl mx-auto">
        <h1 className="text-4xl md:text-5xl font-heading font-light mb-12" data-testid="checkout-title">
          Checkout
        </h1>

        <div className="grid lg:grid-cols-2 gap-8">
          {/* Payment Method Selection */}
          <div>
            <Card className="p-6 mb-6" data-testid="payment-methods">
              <h2 className="text-2xl font-heading mb-6">Payment Method</h2>
              <RadioGroup value={paymentMethod} onValueChange={setPaymentMethod}>
                <div className="flex items-center space-x-2 p-4 border rounded-lg hover:bg-stone-50 cursor-pointer mb-3">
                  <RadioGroupItem value="stripe" id="stripe" data-testid="stripe-radio" />
                  <Label htmlFor="stripe" className="flex-1 cursor-pointer">
                    <div className="font-semibold">💳 Credit/Debit Card</div>
                    <div className="text-sm text-stone-600">Secure payment with Stripe</div>
                  </Label>
                </div>

                <div className="flex items-center space-x-2 p-4 border rounded-lg hover:bg-stone-50 cursor-pointer mb-3">
                  <RadioGroupItem value="paypal" id="paypal" data-testid="paypal-radio" />
                  <Label htmlFor="paypal" className="flex-1 cursor-pointer">
                    <div className="font-semibold">🅿️ PayPal</div>
                    <div className="text-sm text-stone-600">Fast and secure with PayPal</div>
                  </Label>
                </div>

                <div className="flex items-center space-x-2 p-4 border rounded-lg hover:bg-stone-50 cursor-pointer">
                  <RadioGroupItem value="razorpay" id="razorpay" data-testid="razorpay-radio" />
                  <Label htmlFor="razorpay" className="flex-1 cursor-pointer">
                    <div className="font-semibold">💰 Razorpay</div>
                    <div className="text-sm text-stone-600">UPI, Cards, Wallets</div>
                  </Label>
                </div>
              </RadioGroup>
            </Card>

            {/* Payment Forms */}
            <Card className="p-6" data-testid="payment-form">
              {paymentMethod === 'stripe' && (
                stripePromise && clientSecret ? (
                  <Elements stripe={stripePromise} options={stripeOptions}>
                    <StripeCheckoutForm
                      clientSecret={clientSecret}
                      amount={getCartTotal()}
                      onSuccess={handlePaymentSuccess}
                    />
                  </Elements>
                ) : (
                  <div className="text-center py-8 text-stone-600">
                    <p className="mb-2">Stripe payment is not configured.</p>
                    <p className="text-sm">Please add your Stripe API keys to enable card payments.</p>
                  </div>
                )
              )}

              {paymentMethod === 'paypal' && (
                process.env.REACT_APP_PAYPAL_CLIENT_ID ? (
                  <PayPalScriptProvider
                    options={{
                      clientId: process.env.REACT_APP_PAYPAL_CLIENT_ID,
                      currency: 'USD',
                    }}
                  >
                    <PayPalButtons
                      style={{ layout: 'vertical' }}
                      createOrder={(data, actions) => {
                        return actions.order.create({
                          purchase_units: [
                            {
                              amount: {
                                value: getCartTotal().toFixed(2),
                              },
                            },
                          ],
                        });
                      }}
                      onApprove={(data, actions) => {
                        return actions.order.capture().then((details) => {
                          handlePaymentSuccess({
                            payment_id: details.id,
                            method: 'paypal',
                          });
                        });
                      }}
                      data-testid="paypal-buttons"
                    />
                  </PayPalScriptProvider>
                ) : (
                  <div className="text-center py-8 text-stone-600">
                    <p className="mb-2">PayPal payment is not configured.</p>
                    <p className="text-sm">Please add your PayPal Client ID to enable PayPal payments.</p>
                  </div>
                )
              )}

              {paymentMethod === 'razorpay' && (
                process.env.REACT_APP_RAZORPAY_KEY_ID ? (
                  <Button
                    className="w-full rounded-full"
                    size="lg"
                    onClick={handleRazorpayPayment}
                    disabled={loading}
                    data-testid="razorpay-button"
                  >
                    {loading ? 'Processing...' : `Pay $${getCartTotal().toFixed(2)} with Razorpay`}
                  </Button>
                ) : (
                  <div className="text-center py-8 text-stone-600">
                    <p className="mb-2">Razorpay payment is not configured.</p>
                    <p className="text-sm">Please add your Razorpay API keys to enable Razorpay payments.</p>
                  </div>
                )
              )}
            </Card>
          </div>

          {/* Order Summary */}
          <div>
            <Card className="p-6 sticky top-24" data-testid="order-summary">
              <h2 className="text-2xl font-heading mb-6">Order Summary</h2>

              <div className="space-y-4 mb-6">
                {cart.items.map((item, index) => (
                  <div key={`${item.product_id}-${item.size}`} className="flex justify-between" data-testid={`summary-item-${index}`}>
                    <div>
                      <p className="font-medium">{item.product_name}</p>
                      <p className="text-sm text-stone-600">
                        {item.size} × {item.quantity}
                      </p>
                    </div>
                    <p className="font-medium">${(item.price * item.quantity).toFixed(2)}</p>
                  </div>
                ))}
              </div>

              <div className="space-y-3 border-t border-stone-200 pt-4">
                <div className="flex justify-between">
                  <span className="text-stone-600">Subtotal</span>
                  <span data-testid="subtotal">${getCartTotal().toFixed(2)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-stone-600">Shipping</span>
                  <span>Free</span>
                </div>
                <div className="flex justify-between text-xl font-heading pt-3 border-t">
                  <span>Total</span>
                  <span data-testid="total">${getCartTotal().toFixed(2)}</span>
                </div>
              </div>
            </Card>
          </div>
        </div>
      </div>
    </div>
  );
};
