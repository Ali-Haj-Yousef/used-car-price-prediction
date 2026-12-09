// Option values below come straight from the training dataset
// (data/raw/car_price_prediction.csv). The `value` is what the API receives
// and must match the dataset exactly; `label` is only what the user reads.

export const MANUFACTURERS = [
  'HYUNDAI', 'TOYOTA', 'MERCEDES-BENZ', 'FORD', 'CHEVROLET', 'BMW', 'LEXUS', 'HONDA',
  'NISSAN', 'VOLKSWAGEN', 'SSANGYONG', 'KIA', 'OPEL', 'MITSUBISHI', 'SUBARU', 'AUDI',
  'MAZDA', 'JEEP', 'DAEWOO', 'DODGE', 'FIAT', 'SUZUKI', 'PORSCHE', 'LAND ROVER', 'VAZ',
  'MINI', 'JAGUAR', 'RENAULT', 'INFINITI', 'CHRYSLER', 'SKODA', 'VOLVO', 'PEUGEOT',
  'BUICK', 'GMC', 'ACURA', 'LINCOLN', 'CADILLAC', 'DAIHATSU', 'GAZ', 'UAZ', 'CITROEN',
  'SCION', 'HUMMER', 'ALFA ROMEO', 'ISUZU', 'MERCURY', 'MOSKVICH', 'MASERATI', 'ROVER',
  'BENTLEY', 'ZAZ', 'SEAT', 'FERRARI', 'SAAB', 'ROLLS-ROYCE', 'TESLA', 'HAVAL', 'LANCIA',
  'LAMBORGHINI', 'PONTIAC', 'SATURN', 'ASTON MARTIN', 'GREATWALL',
];

export const CATEGORIES = [
  { value: 'Sedan', label: 'Sedan' },
  { value: 'Jeep', label: 'Jeep', hint: 'SUV' },
  { value: 'Hatchback', label: 'Hatchback' },
  { value: 'Minivan', label: 'Minivan' },
  { value: 'Coupe', label: 'Coupe' },
  { value: 'Universal', label: 'Universal', hint: 'estate' },
  { value: 'Microbus', label: 'Microbus' },
  { value: 'Goods wagon', label: 'Goods wagon', hint: 'van' },
  { value: 'Pickup', label: 'Pickup' },
  { value: 'Cabriolet', label: 'Cabriolet' },
  { value: 'Limousine', label: 'Limousine' },
];

export const FUEL_TYPES = [
  { value: 'Petrol', label: 'Petrol' },
  { value: 'Diesel', label: 'Diesel' },
  { value: 'Hybrid', label: 'Hybrid' },
  { value: 'Plug-in Hybrid', label: 'Plug-in hybrid' },
  { value: 'LPG', label: 'LPG' },
  { value: 'CNG', label: 'CNG' },
  { value: 'Hydrogen', label: 'Hydrogen' },
];

export const GEARBOXES = [
  { value: 'Automatic', label: 'Automatic' },
  { value: 'Tiptronic', label: 'Tiptronic' },
  { value: 'Manual', label: 'Manual' },
  { value: 'Variator', label: 'Variator', hint: 'CVT' },
];

export const DRIVE_WHEELS = [
  { value: 'Front', label: 'Front' },
  { value: 'Rear', label: 'Rear' },
  { value: '4x4', label: '4x4' },
];

// The dataset stores door counts as spreadsheet-mangled codes.
// We send the code untouched and show it next to a readable label.
export const DOORS = [
  { value: '04-May', label: '4 or 5', hint: '04-May' },
  { value: '02-Mar', label: '2 or 3', hint: '02-Mar' },
  { value: '>5', label: 'More than 5', hint: '>5' },
];

export const WHEELS = [
  { value: 'Left wheel', label: 'Left-hand drive' },
  { value: 'Right-hand drive', label: 'Right-hand drive' },
];

export const LEATHER = [
  { value: 'Yes', label: 'Yes' },
  { value: 'No', label: 'No' },
];

export const COLORS = [
  { value: 'Black', swatch: '#1B1C1E' },
  { value: 'White', swatch: '#FFFFFF' },
  { value: 'Silver', swatch: '#C3C8CD' },
  { value: 'Grey', swatch: '#7C838B' },
  { value: 'Blue', swatch: '#2B55B5' },
  { value: 'Sky blue', swatch: '#7EC2EB' },
  { value: 'Red', swatch: '#D2312A' },
  { value: 'Carnelian red', swatch: '#A3171B' },
  { value: 'Green', swatch: '#2F7A4E' },
  { value: 'Orange', swatch: '#EE7A22' },
  { value: 'Yellow', swatch: '#F2CF2C' },
  { value: 'Golden', swatch: '#C49B3A' },
  { value: 'Beige', swatch: '#D9C8A4' },
  { value: 'Brown', swatch: '#6B4A33' },
  { value: 'Purple', swatch: '#6A3FA0' },
  { value: 'Pink', swatch: '#E78DB6' },
].map((c) => ({ ...c, label: c.value }));

// The car used by "Fill in an example car" — identical to the sample request
// in the frontend brief.
export const EXAMPLE_CAR = {
  Levy: '765',
  Manufacturer: 'TOYOTA',
  Model: 'Camry',
  'Prod. year': '2018',
  Category: 'Sedan',
  'Leather interior': 'Yes',
  'Fuel type': 'Petrol',
  'Engine volume': '2.5',
  Mileage: '120000',
  Cylinders: '4',
  'Gear box type': 'Automatic',
  'Drive wheels': 'Front',
  Doors: '04-May',
  Wheel: 'Left wheel',
  Color: 'Black',
  Airbags: '8',
};

// Number of rows in the source dataset — shown on the home page odometer.
export const DATASET_ROWS = 19237;
