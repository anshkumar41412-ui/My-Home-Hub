from django.core.management.base import BaseCommand
from portal.models import Property
from decimal import Decimal
import random
class Command(BaseCommand):
 help='Create realistic fictional sample listings for demonstration.'
 def add_arguments(self,parser): parser.add_argument('--count',type=int,default=750)
 def handle(self,*args,**opts):
  cities=[('Delhi','Delhi'),('Noida','Uttar Pradesh'),('Gurgaon','Haryana'),('Meerut','Uttar Pradesh'),('Moradabad','Uttar Pradesh'),('Lucknow','Uttar Pradesh'),('Ghaziabad','Uttar Pradesh'),('Agra','Uttar Pradesh'),('Jaipur','Rajasthan'),('Mumbai','Maharashtra'),('Pune','Maharashtra'),('Bengaluru','Karnataka'),('Hyderabad','Telangana'),('Chennai','Tamil Nadu'),('Kolkata','West Bengal')]
  types=['Apartment','Villa','Independent House','Commercial','Plot']
  imgs=['photo-1600585154340-be6161a56a0c','photo-1600607687920-4e2a09cf159d','photo-1600566753086-00f18fb6b3ea','photo-1600047509807-ba8f99d2cdde','photo-1600210492486-724fe5c67fb0','photo-1497366754035-f200968a6e72']
  batch=[]
  for i in range(opts['count']):
   city,state=random.choice(cities); typ=random.choice(types); mode=random.choice(['Buy','Buy','Buy','Rent'])
   price=Decimal(random.randint(8000,25000000) if mode=='Rent' else random.randint(1800000,35000000))
   beds=random.randint(1,5)
   batch.append(Property(title=f'{random.choice(["Green","Premium","Modern","Elegant","Spacious","Urban","Sunrise","Lakeview"])} {typ} {i+1:04d}',description='Fictional sample listing created for the MyHomeHub academic demonstration. Verify all details independently before any real-world transaction.',property_type=typ,listing_type=mode,price=price,city=city,state=state,address=f'Sector {random.randint(1,150)}, {city}',bedrooms=0 if typ in ['Commercial','Plot'] else beds,bathrooms=random.randint(1,4),area_sqft=random.randint(450,4500),image_url=f'https://images.unsplash.com/{random.choice(imgs)}?auto=format&fit=crop&w=1000&q=80',is_approved=True))
  Property.objects.bulk_create(batch)
  self.stdout.write(self.style.SUCCESS(f'Created {len(batch)} fictional demo listings.'))
