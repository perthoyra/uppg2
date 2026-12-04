import { useState, type FormEvent } from 'react'
import type { Customer } from '../api/orderApi'

type CustomerField = keyof Customer
type CustomerErrors = Partial<Record<CustomerField, string>>

interface CustomerFormProps {
  /** Called with the trimmed, validated values when the form is submitted. */
  onSubmit: (customer: Customer) => void
  onCancel: () => void
  /** True while the order is being sent; disables the buttons. */
  isSubmitting: boolean
  /** Error from sending the order, shown above the buttons. */
  submitError: string | null
}

/** Form fields in display order: field name, label and browser autocomplete hint. */
const FIELDS: { name: CustomerField; label: string; autoComplete: string }[] = [
  { name: 'firstName', label: 'Förnamn', autoComplete: 'given-name' },
  { name: 'lastName', label: 'Efternamn', autoComplete: 'family-name' },
  { name: 'streetAddress', label: 'Gatuadress', autoComplete: 'street-address' },
  { name: 'postalCode', label: 'Postnummer', autoComplete: 'postal-code' },
  { name: 'city', label: 'Ort', autoComplete: 'address-level2' },
]

/** Longest value pyapi accepts for each field, in characters. */
const MAX_LENGTH = 100

/** Swedish postal code: five digits, optionally with a space after the third ("123 45"). */
const POSTAL_CODE_PATTERN = /^\d{3} ?\d{2}$/

const EMPTY_CUSTOMER: Customer = {
  firstName: '',
  lastName: '',
  streetAddress: '',
  postalCode: '',
  city: '',
}

function trimCustomer(customer: Customer): Customer {
  return {
    firstName: customer.firstName.trim(),
    lastName: customer.lastName.trim(),
    streetAddress: customer.streetAddress.trim(),
    postalCode: customer.postalCode.trim(),
    city: customer.city.trim(),
  }
}

/** Returns an error message per invalid field; an empty object means the customer is valid. */
function validateCustomer(customer: Customer): CustomerErrors {
  const errors: CustomerErrors = {}
  for (const field of FIELDS) {
    const value = customer[field.name]
    if (value === '') errors[field.name] = `${field.label} måste fyllas i.`
    else if (value.length > MAX_LENGTH) {
      errors[field.name] = `${field.label} får vara högst ${MAX_LENGTH} tecken.`
    }
  }
  if (!errors.postalCode && !POSTAL_CODE_PATTERN.test(customer.postalCode)) {
    errors.postalCode = 'Postnummer ska vara fem siffror, t.ex. 123 45.'
  }
  return errors
}

/** Asks for the customer's name and address before an order is placed. */
function CustomerForm({ onSubmit, onCancel, isSubmitting, submitError }: CustomerFormProps) {
  const [customer, setCustomer] = useState<Customer>(EMPTY_CUSTOMER)
  const [errors, setErrors] = useState<CustomerErrors>({})

  function updateField(name: CustomerField, value: string) {
    setCustomer((current) => ({ ...current, [name]: value }))
  }

  function submitForm(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const trimmed = trimCustomer(customer)
    const validationErrors = validateCustomer(trimmed)
    setErrors(validationErrors)
    if (Object.keys(validationErrors).length === 0) onSubmit(trimmed)
  }

  return (
    <form className="customer-form" onSubmit={submitForm} noValidate>
      <fieldset>
        <legend>Kunduppgifter</legend>
        {FIELDS.map((field) => {
          const inputId = `customer-${field.name}`
          const errorId = `${inputId}-error`
          const error = errors[field.name]
          return (
            <div key={field.name} className="customer-field">
              <label htmlFor={inputId}>{field.label}</label>
              <input
                id={inputId}
                name={field.name}
                autoComplete={field.autoComplete}
                inputMode={field.name === 'postalCode' ? 'numeric' : undefined}
                value={customer[field.name]}
                onChange={(event) => updateField(field.name, event.target.value)}
                maxLength={MAX_LENGTH}
                required
                aria-invalid={error ? true : undefined}
                aria-describedby={error ? errorId : undefined}
              />
              {error && (
                <span id={errorId} className="field-error">
                  {error}
                </span>
              )}
            </div>
          )
        })}
      </fieldset>
      {submitError && (
        <p role="alert" className="field-error">
          Beställningen kunde inte skickas: {submitError}
        </p>
      )}
      <button type="submit" disabled={isSubmitting}>
        {isSubmitting ? 'Skickar…' : 'Skicka beställning'}
      </button>{' '}
      <button type="button" onClick={onCancel} disabled={isSubmitting}>
        Avbryt
      </button>
    </form>
  )
}

export default CustomerForm
