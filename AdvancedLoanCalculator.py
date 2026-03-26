import os
from datetime import date
import pandas as pd
from calendar import monthrange


class LoanDetails:
    def __init__(
        self,
        loan_name: str,
        loan_amount: float,
        annual_interest_rate: float,
        loan_term_years: int,
        first_emi_date: date = None,
        disbursment_date: date = None,
        emi_amount: float = 0.0,
        loan_disbursals=None,
        interest_rates=None,
        additional_payments=None,
        extraEMI=None,
    ):
        self.loan_name = loan_name
        self.loan_amount = loan_amount
        self.annual_interest_rate = annual_interest_rate
        self.loan_term_years = loan_term_years
        self.first_emi_date = first_emi_date
        self.disbursment_date = disbursment_date
        self.emi_amount = emi_amount
        self.loan_disbursals = loan_disbursals or []
        self.interest_rates = interest_rates or []
        self.additional_payments = additional_payments or []
        self.extraEMI = extraEMI or LoanDetails.ExtraEMI(
            0.0, date(9999, 12, 31), date(9999, 12, 31)
        )

    class InterestRates:
        def __init__(
            self,
            rate: float,
            effective_start_date: date,
            effective_end_date: date = date(9999, 12, 31),
        ):
            self.effective_start_date = effective_start_date
            self.effective_end_date = effective_end_date
            self.rate = rate

    class AdditionalPayment:
        def __init__(self, payment_date: date, amount: float):
            self.payment_date = payment_date
            self.amount = amount

        def __repr__(self):
            return f"AdditionalPayment(date={self.payment_date}, amount={self.amount:.2f})"

    class LoanDisbursal:
        def __init__(self, disbursal_date: date, amount: float):
            self.disbursal_date = disbursal_date
            self.amount = amount

        def __repr__(self):
            return f"LoanDisbursal(date={self.disbursal_date}, amount={self.amount:.2f})"

    class ExtraEMI:
        def __init__(
            self,
            amount=0.00,
            start_date=date(9999, 12, 31),
            end_date=date(9999, 12, 31),
        ):
            self.amount = amount
            self.start_date = start_date
            self.end_date = end_date


def last_day_of_month(dt):
    return date(dt.year, dt.month, monthrange(dt.year, dt.month)[1])


def next_payment_date(c_dt, fp_dt):
    if c_dt.month == 12:
        return date(c_dt.year + 1, 1, fp_dt.day)
    else:
        try:
            return date(c_dt.year, c_dt.month + 1, fp_dt.day)
        except ValueError:
            return last_day_of_month(date(c_dt.year, c_dt.month + 1, 1))


def next_day(dt):
    try:
        return dt.replace(day=dt.day + 1)
    except ValueError:
        if dt.month == 12:
            return date(dt.year + 1, 1, 1)
        else:
            return date(dt.year, dt.month + 1, 1)


def generate_amortization_schedule(loan: LoanDetails):
    schedule = []

    # Prepare disbursal events sorted by date
    disbursals = sorted(loan.loan_disbursals, key=lambda x: x.disbursal_date)

    principal = 0.0
    term_months = loan.loan_term_years * 12
    current_date = loan.first_emi_date
    month_start = (
        loan.loan_disbursals[0].disbursal_date
        if loan.loan_disbursals
        else loan.disbursment_date
    )

    # Prepare additional payments sorted by date
    additional_payments = sorted(loan.additional_payments, key=lambda x: x.payment_date)

    # Prepare interest rates sorted by start date
    rates = sorted(loan.interest_rates, key=lambda x: x.effective_start_date)

    for month in range(term_months):
        day = month_start
        emi = loan.emi_amount
        addl_payment = 0.0
        addl_disbursal = 0.0

        # Calculate interest daily
        interest = 0.0
        applicable_rate = loan.annual_interest_rate

        while day < current_date:
            for r in rates:
                if r.effective_start_date <= day <= r.effective_end_date:
                    applicable_rate = r.rate
                    break

            for p in disbursals:
                if p.disbursal_date == day:
                    addl_disbursal = p.amount
                    principal += p.amount

            daily_rate = applicable_rate / 365 / 100
            interest += principal * daily_rate

            for a in additional_payments:
                if a.payment_date == day:
                    addl_payment = a.amount
                    principal -= addl_payment

            day = next_day(day)

        if loan.extraEMI.start_date <= day <= loan.extraEMI.end_date:
            emi = emi + loan.extraEMI.amount

        principal_payment = emi - interest

        if principal_payment > principal:
            principal_payment = principal
            emi = interest + principal_payment

        principal -= principal_payment

        if principal < 0:
            principal = 0

        schedule.append(
            {
                "date": current_date,
                "emi": round(emi, 2),
                "interest": round(interest, 2),
                "principal_payment": round(principal_payment, 2),
                "additional_payment": round(addl_payment, 2),
                "remaining_principal": round(principal, 2),
                "disbursal": round(addl_disbursal, 2),
                "rate_change": round(applicable_rate, 2),
            }
        )

        month_start = current_date
        current_date = next_payment_date(current_date, loan.first_emi_date)

        if principal <= 0:
            break

    return schedule


if __name__ == "__main__":
    loanDetails = [
        LoanDetails(
            loan_name="HLFastPace",
            loan_amount=11700000.00,
            annual_interest_rate=8.25,
            loan_term_years=12,
            first_emi_date=date(2025, 5, 1),
            disbursment_date=date(2025, 3, 31),
            emi_amount=130000.00,
            loan_disbursals=[
                LoanDetails.LoanDisbursal(date(2025, 3, 31), 6900000.00),
                LoanDetails.LoanDisbursal(date(2025, 11, 15), 800000.00),
                LoanDetails.LoanDisbursal(date(2026, 1, 15), 750000.00),
                LoanDetails.LoanDisbursal(date(2026, 2, 15), 750000.00),
                LoanDetails.LoanDisbursal(date(2026, 4, 1), 2500000.00),
            ],
            interest_rates=[
                LoanDetails.InterestRates(8.25, date(2025, 3, 31), date(2025, 4, 15)),
                LoanDetails.InterestRates(8.0, date(2025, 5, 16), date(2025, 6, 15)),
                LoanDetails.InterestRates(7.50, date(2025, 6, 16), date(9999, 12, 31)),
            ],
            additional_payments=[
                LoanDetails.AdditionalPayment(date(2025, 4, 12), 130000.00),
                LoanDetails.AdditionalPayment(date(2025, 5, 12), 20.00),
            ],
            extraEMI=LoanDetails.ExtraEMI(
                52000.00, date(2030, 9, 6), date(9999, 12, 31)
            ),
        ),
        LoanDetails(
            loan_name="HLNormal",
            loan_amount=11700000.00,
            annual_interest_rate=8.25,
            loan_term_years=12,
            first_emi_date=date(2025, 5, 1),
            disbursment_date=date(2025, 3, 31),
            emi_amount=130000.00,
            loan_disbursals=[
                LoanDetails.LoanDisbursal(date(2025, 3, 31), 11700000.00),
            ],
            interest_rates=[
                LoanDetails.InterestRates(7.5, date(2025, 3, 31), date(9999, 12, 31)),
            ],
        ),
        LoanDetails(
            loan_name="PersonalLoan",
            loan_amount=2450000.00,
            annual_interest_rate=9.99,
            loan_term_years=5,
            first_emi_date=date(2025, 10, 5),
            disbursment_date=date(2025, 9, 12),
            emi_amount=52044.00,
            loan_disbursals=[
                LoanDetails.LoanDisbursal(date(2025, 9, 12), 2450000.00),
            ],
            interest_rates=[
                LoanDetails.InterestRates(9.99, date(2025, 9, 12), date(9999, 12, 31)),
            ],
        ),
    ]

    excel_file = "amortization_schedule.xlsx"

    if isinstance(loanDetails, (list, tuple)):
        with pd.ExcelWriter(excel_file, engine="openpyxl") as writer:
            for loan in loanDetails:
                amortization_schedule = generate_amortization_schedule(loan)
                df = pd.DataFrame(amortization_schedule)
                sheet_name = loan.loan_name
                df.to_excel(writer, sheet_name=sheet_name, index=False)

                worksheet = writer.sheets[sheet_name]
                for col_idx, column in enumerate(df.columns, start=1):
                    max_len = max(
                        df[column].astype(str).map(len).max(),
                        len(str(column)),
                    )
                    worksheet.column_dimensions[chr(64 + col_idx)].width = max_len + 2

        print(f"Amortization schedules saved to {excel_file}")

    else:
        amortization_schedule = generate_amortization_schedule(loanDetails)
        df = pd.DataFrame(amortization_schedule)
        df.to_excel(excel_file, index=False)
        print(f"Amortization schedule saved to {excel_file}")

    exit()