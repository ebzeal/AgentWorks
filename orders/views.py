from django.shortcuts import get_object_or_404, render
from .models import Order, RefundRequest
from django.contrib.auth.decorators import login_required


# Create your views here.
@login_required
def order_list(request):
    orders = Order.objects.filter(user=request.user)
    context = {"orders": orders}
    return render(request, "orders_list.html", context)


def order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    # get refund history for this order
    refunds = RefundRequest.objects.filter(order=order).order_by("-created_at")
    context = {"order": order, "refunds": refunds}
    return render(request, "order_detail.html", context)
