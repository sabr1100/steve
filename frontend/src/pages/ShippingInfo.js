import React from 'react';
import { Package, Truck, Globe, Clock } from 'lucide-react';

export const ShippingInfo = () => {
  return (
    <div className="min-h-screen bg-purple-25 py-12 px-6 lg:px-12">
      <div className="max-w-4xl mx-auto">
        <div className="text-center mb-12">
          <h1 className="text-4xl md:text-5xl font-heading font-light mb-4">Shipping Information</h1>
          <p className="text-lg text-stone-600">
            Everything you need to know about our shipping policies and delivery times.
          </p>
        </div>

        <div className="space-y-6">
          {/* Free Shipping */}
          <div className="bg-white rounded-2xl p-8">
            <div className="flex items-start gap-4">
              <div className="flex-shrink-0 w-12 h-12 bg-green-100 rounded-full flex items-center justify-center">
                <Package className="h-6 w-6 text-green-600" />
              </div>
              <div className="flex-1">
                <h2 className="text-2xl font-heading font-light mb-2">FREE Shipping</h2>
                <p className="text-stone-600 mb-4">
                  We offer FREE standard shipping on all orders within the United States!
                </p>
                <ul className="space-y-2 text-sm text-stone-600">
                  <li>✓ No minimum order required</li>
                  <li>✓ All products ship for free</li>
                  <li>✓ Tracking number provided</li>
                </ul>
              </div>
            </div>
          </div>

          {/* Delivery Times */}
          <div className="bg-white rounded-2xl p-8">
            <div className="flex items-start gap-4">
              <div className="flex-shrink-0 w-12 h-12 bg-purple-100 rounded-full flex items-center justify-center">
                <Clock className="h-6 w-6 text-purple-600" />
              </div>
              <div className="flex-1">
                <h2 className="text-2xl font-heading font-light mb-4">Delivery Times</h2>
                
                <div className="space-y-4">
                  <div className="border-l-4 border-purple-600 pl-4">
                    <h3 className="font-medium mb-1">United States</h3>
                    <p className="text-sm text-stone-600">5-7 business days (Standard Shipping)</p>
                  </div>

                  <div className="border-l-4 border-blue-600 pl-4">
                    <h3 className="font-medium mb-1">Canada</h3>
                    <p className="text-sm text-stone-600">7-10 business days</p>
                  </div>

                  <div className="border-l-4 border-stone-400 pl-4">
                    <h3 className="font-medium mb-1">International</h3>
                    <p className="text-sm text-stone-600">10-15 business days</p>
                  </div>
                </div>

                <p className="text-xs text-stone-500 mt-4">
                  * Processing time: 1-2 business days before shipment
                </p>
              </div>
            </div>
          </div>

          {/* Tracking */}
          <div className="bg-white rounded-2xl p-8">
            <div className="flex items-start gap-4">
              <div className="flex-shrink-0 w-12 h-12 bg-blue-100 rounded-full flex items-center justify-center">
                <Truck className="h-6 w-6 text-blue-600" />
              </div>
              <div className="flex-1">
                <h2 className="text-2xl font-heading font-light mb-2">Order Tracking</h2>
                <p className="text-stone-600 mb-4">
                  Once your order ships, you'll receive:
                </p>
                <ul className="space-y-2 text-sm text-stone-600">
                  <li>✓ Email confirmation with tracking number</li>
                  <li>✓ Real-time tracking updates</li>
                  <li>✓ Estimated delivery date</li>
                  <li>✓ Access to tracking in your account dashboard</li>
                </ul>
              </div>
            </div>
          </div>

          {/* International Shipping */}
          <div className="bg-white rounded-2xl p-8">
            <div className="flex items-start gap-4">
              <div className="flex-shrink-0 w-12 h-12 bg-orange-100 rounded-full flex items-center justify-center">
                <Globe className="h-6 w-6 text-orange-600" />
              </div>
              <div className="flex-1">
                <h2 className="text-2xl font-heading font-light mb-2">International Orders</h2>
                <p className="text-stone-600 mb-4">
                  We ship worldwide! Please note:
                </p>
                <ul className="space-y-2 text-sm text-stone-600">
                  <li>• International shipping rates calculated at checkout</li>
                  <li>• Customs fees and import duties may apply</li>
                  <li>• Customer is responsible for customs charges</li>
                  <li>• Some countries may have restricted shipping</li>
                </ul>
              </div>
            </div>
          </div>

          {/* Shipping Issues */}
          <div className="bg-purple-50 rounded-2xl p-8">
            <h2 className="text-2xl font-heading font-light mb-4">Shipping Issues?</h2>
            <p className="text-stone-600 mb-4">
              If you experience any issues with your shipment, please contact us:
            </p>
            <a 
              href="mailto:healermarah@gmail.com" 
              className="inline-flex items-center gap-2 bg-purple-600 text-white px-6 py-3 rounded-full hover:bg-purple-700 transition-colors"
            >
              Contact Support
            </a>
          </div>
        </div>
      </div>
    </div>
  );
};
