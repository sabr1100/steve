import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { Button } from '../components/ui/button';
import { RadioGroup, RadioGroupItem } from '../components/ui/radio-group';
import { Label } from '../components/ui/label';
import { useCart } from '../contexts/CartContext';
import { useAuth } from '../contexts/AuthContext';
import { API_URL } from '../lib/utils';
import { toast } from 'sonner';
import { CreditCard, Loader2, ShoppingBag } from 'lucide-react';

export const Checkout = () => {
  const navigate = useNavigate();
  const [paymentMethod, setPaymentMethod] = useState('stripe');
  const [loading, setLoading] = useState(false);
  const { cart, getCartTotal } = useCart();
  const { user } = useAuth();

  const cartItems = cart?.items || cart || [];

  useEffect(() => {
    if (!cartItems || cartItems.length === 0) {
      toast.error('Your cart is empty');
      navigate('/cart');
    }
  }, [cartItems, navigate]);

  const handleCheckout = async () => {
    if (!cartItems || cartItems.length === 0) {
      toast.error('Your cart is empty');
      return;
    }

    setLoading(true);

    try {
      const origin = window.location.origin;

      if (paymentMethod === 'stripe') {
        // If user is logged in, use authenticated checkout
        if (user) {
          const token = localStorage.getItem('token');
          const response = await axios.post(
            `${API_URL}/payments/stripe/checkout`,
            {
              success_url: `${origin}/order-success?session_id={CHECKOUT_SESSION_ID}`,
              cancel_url: `${origin}/checkout`
            },
            {
              headers: { Authorization: `Bearer ${token}` }
            }
          );
          window.location.href = response.data.url;
        } else {
          // Guest checkout - no authentication required
          const response = await axios.post(
            `${API_URL}/payments/stripe/guest-checkout`,
            {
              cart_items: cartItems,
              email: 'guest@healermarah.com',
              success_url: `${origin}/order-success?session_id={CHECKOUT_SESSION_ID}`,
              cancel_url: `${origin}/checkout`
            }
          );
          window.location.href = response.data.url;
        }
      } else if (paymentMethod === 'paypal') {
        toast.info('PayPal integration coming soon!');
        setLoading(false);
      }
    } catch (error) {
      console.error('Checkout error:', error);
      toast.error(error.response?.data?.detail || 'Checkout failed. Please try again.');
      setLoading(false);
    }
  };

  const cartTotal = getCartTotal();

  return (
    <div className="min-h-screen bg-purple-25 py-12 px-6 lg:px-12">
      <div className="max-w-6xl mx-auto">
        <h1 className="text-4xl md:text-5xl font-heading font-light mb-8">Checkout</h1>

        <div className="grid md:grid-cols-3 gap-8">
          {/* Order Summary */}
          <div className="md:col-span-2">
            {/* Login Prompt for Guest Users */}
            {!user && (
              <div className="bg-purple-50 border-2 border-purple-200 rounded-2xl p-6 mb-6">
                <h3 className="text-xl font-heading font-light mb-3">Account Required</h3>
                <p className="text-stone-600 mb-4">
                  You need to be logged in to complete your purchase. Already have an account?
                </p>
                <div className="flex gap-3">
                  <Button
                    onClick={() => navigate('/login?redirect=/checkout')}
                    className="rounded-full bg-purple-600 hover:bg-purple-700"
                  >
                    Login
                  </Button>
                  <Button
                    onClick={() => navigate('/register?redirect=/checkout')}
                    variant="outline"
                    className="rounded-full"
                  >
                    Create Account
                  </Button>
                </div>
              </div>
            )}

            <div className="bg-white rounded-2xl p-8 mb-6">
              <h2 className="text-2xl font-heading font-light mb-6">Order Summary</h2>
              
              {cartItems && cartItems.length > 0 ? (
                <div className="space-y-4">
                  {cartItems.map((item, idx) => (
                    <div key={idx} className="flex items-center gap-4 p-4 bg-purple-50 rounded-xl">
                      {item.image_url && (
                        <div className="w-20 h-20 bg-white rounded-lg flex items-center justify-center p-2 flex-shrink-0">
                          <img
                            src={item.image_url}
                            alt={item.product_name}
                            className="w-full h-full object-contain"
                          />
                        </div>
                      )}
                      <div className="flex-1">
                        <h3 className="font-medium">{item.product_name}</h3>
                        <p className="text-sm text-stone-600">Size: {item.size}</p>
                        <p className="text-sm text-stone-600">Quantity: {item.quantity}</p>
                      </div>
                      <p className="text-lg font-semibold text-purple-900">
                        ${(item.price * item.quantity).toFixed(2)}
                      </p>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="text-center py-8">
                  <ShoppingBag className="h-16 w-16 mx-auto mb-4 text-stone-400" />
                  <p className="text-stone-600">Your cart is empty</p>
                </div>
              )}
            </div>

            {/* Payment Method Selection */}
            <div className="bg-white rounded-2xl p-8">
              <h2 className="text-2xl font-heading font-light mb-6">Payment Method</h2>
              
              <RadioGroup value={paymentMethod} onValueChange={setPaymentMethod}>
                <div className="space-y-4">
                  <div className="flex items-center space-x-3 p-4 border-2 border-purple-200 rounded-xl hover:border-purple-400 transition-colors">
                    <RadioGroupItem value="stripe" id="stripe" />
                    <Label
                      htmlFor="stripe"
                      className="flex items-center gap-3 cursor-pointer flex-1"
                    >
                      <CreditCard className="h-5 w-5 text-purple-600" />
                      <div>
                        <p className="font-medium">Credit / Debit Card</p>
                        <p className="text-sm text-stone-500">Pay securely with Stripe</p>
                      </div>
                    </Label>
                  </div>

                  <div className="flex items-center space-x-3 p-4 border-2 border-stone-200 rounded-xl opacity-50">
                    <RadioGroupItem value="paypal" id="paypal" disabled />
                    <Label
                      htmlFor="paypal"
                      className="flex items-center gap-3 cursor-not-allowed flex-1"
                    >
                      <div className="h-5 w-5">💳</div>
                      <div>
                        <p className="font-medium">PayPal</p>
                        <p className="text-sm text-stone-500">Coming soon</p>
                      </div>
                    </Label>
                  </div>
                </div>
              </RadioGroup>

              <div className="mt-6 p-4 bg-purple-50 rounded-xl">
                <p className="text-sm text-stone-600">
                  🔒 Your payment information is secure and encrypted
                </p>
              </div>
            </div>
          </div>

          {/* Price Summary */}
          <div className="md:col-span-1">
            <div className="bg-white rounded-2xl p-8 sticky top-6">
              <h3 className="text-xl font-heading font-light mb-6">Price Details</h3>
              
              <div className="space-y-3 mb-6">
                <div className="flex justify-between text-stone-600">
                  <span>Subtotal</span>
                  <span>${cartTotal.toFixed(2)}</span>
                </div>
                <div className="flex justify-between text-stone-600">
                  <span>Shipping</span>
                  <span className="text-green-600">FREE</span>
                </div>
                <div className="flex justify-between text-stone-600">
                  <span>Tax</span>
                  <span>Calculated at checkout</span>
                </div>
                <div className="border-t border-stone-200 pt-3 mt-3">
                  <div className="flex justify-between items-center">
                    <span className="text-lg font-semibold">Total</span>
                    <span className="text-2xl font-bold text-purple-900">
                      ${cartTotal.toFixed(2)}
                    </span>
                  </div>
                </div>
              </div>

              <Button
                onClick={handleCheckout}
                disabled={loading || !cartItems || cartItems.length === 0}
                className="w-full rounded-full bg-purple-600 hover:bg-purple-700"
                size="lg"
              >
                {loading ? (
                  <>
                    <Loader2 className="mr-2 h-5 w-5 animate-spin" />
                    Processing...
                  </>
                ) : (
                  <>
                    Proceed to Payment
                  </>
                )}
              </Button>

              <p className="text-xs text-center text-stone-500 mt-4">
                By continuing, you agree to our Terms & Conditions
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
