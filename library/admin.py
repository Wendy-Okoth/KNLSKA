
from django.contrib import admin
from .models import Book, Loan

@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    # This shows the Unique Tag (Counterfeit ID) in the list
    list_display = ('title', 'author', 'isbn', 'unique_tag', 'is_available')
    readonly_fields = ('unique_tag',) # Prevents manual editing of the ID
    search_fields = ('title', 'isbn')

@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    list_display = ('book', 'user', 'borrowed_date', 'due_date', 'returned_date')
    list_filter = ('due_date', 'returned_date')
