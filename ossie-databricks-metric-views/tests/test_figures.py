from decimal import Decimal

from ossie_dbx.figures import net_sales_by_year, net_sales_figures


def test_three_net_sales_figures():
    f = net_sales_figures()
    assert f.rows == 4973
    assert f.gross_sales == Decimal("1791175.72")
    assert f.returns_amount == Decimal("136742.44")
    assert f.net_sales == Decimal("1654433.28")
    assert f.signed_amount == Decimal("1640580.02")


def test_signed_amount_differs_because_of_negative_sale_lines():
    f = net_sales_figures()
    assert f.negative_sale_lines == 66
    assert f.signed_amount != f.net_sales


def test_years_cover_2024_and_2025():
    years = net_sales_by_year()
    assert years["2024"] == Decimal("356924.71")
    assert years["2025"] == Decimal("1290501.58")
