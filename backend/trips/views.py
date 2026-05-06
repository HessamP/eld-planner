from rest_framework import serializers
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .geocoder import geocode_location, get_route
from .hos_engine import plan_trip, CargoType


class TripInputSerializer(serializers.Serializer):
    current_location = serializers.CharField(max_length=200)
    pickup_location = serializers.CharField(max_length=200)
    dropoff_location = serializers.CharField(max_length=200)
    current_cycle_used = serializers.FloatField(min_value=0, max_value=70)
    cargo_type = serializers.ChoiceField(
        choices=['general', 'hazmat', 'explosives'],
        default='general',
    )


class TripPlanView(APIView):
    def post(self, request):
        serializer = TripInputSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        current_loc = data['current_location']
        pickup_loc = data['pickup_location']
        dropoff_loc = data['dropoff_location']
        cycle_used = data['current_cycle_used']
        cargo_type = data['cargo_type']

        current_coords = geocode_location(current_loc)
        pickup_coords = geocode_location(pickup_loc)
        dropoff_coords = geocode_location(dropoff_loc)

        if not current_coords:
            return Response({'error': f"Could not geocode: '{current_loc}'"}, status=400)
        if not pickup_coords:
            return Response({'error': f"Could not geocode: '{pickup_loc}'"}, status=400)
        if not dropoff_coords:
            return Response({'error': f"Could not geocode: '{dropoff_loc}'"}, status=400)

        route_data = get_route(current_coords, pickup_coords, dropoff_coords)
        dist_to_pickup = route_data['dist_to_pickup_miles']
        dist_pickup_to_dropoff = route_data['dist_pickup_to_dropoff_miles']

        plan = plan_trip(
            current_location=current_loc,
            pickup_location=pickup_loc,
            dropoff_location=dropoff_loc,
            current_cycle_used=cycle_used,
            distance_to_pickup=dist_to_pickup,
            distance_pickup_to_dropoff=dist_pickup_to_dropoff,
            cargo_type=cargo_type,
            route_geometry=route_data.get('geometry'),
            waypoints=[
                {'name': current_loc, 'lat': current_coords[0], 'lon': current_coords[1], 'type': 'origin'},
                {'name': pickup_loc,  'lat': pickup_coords[0],  'lon': pickup_coords[1],  'type': 'pickup'},
                {'name': dropoff_loc, 'lat': dropoff_coords[0], 'lon': dropoff_coords[1], 'type': 'dropoff'},
            ]
        )

        CARGO_LABELS = {
            'general': 'General Freight',
            'hazmat': 'Hazmat (Non-Explosive)',
            'explosives': 'Explosives – Division 1.1/1.2/1.3',
        }

        response = {
            'trip_summary': {
                'current_location': current_loc,
                'pickup_location': pickup_loc,
                'dropoff_location': dropoff_loc,
                'current_cycle_used': cycle_used,
                'cargo_type': cargo_type,
                'cargo_label': CARGO_LABELS.get(cargo_type, cargo_type),
                'total_distance_miles': plan.total_distance_miles,
                'dist_to_pickup_miles': dist_to_pickup,
                'dist_pickup_to_dropoff_miles': dist_pickup_to_dropoff,
                'total_trip_hours': plan.total_trip_hours,
                'num_days': len(plan.daily_logs),
                'route_source': route_data.get('source', 'unknown'),
                'hazmat_warnings': plan.hazmat_warnings,
            },
            'waypoints': plan.waypoints,
            'route_geometry': plan.route_geometry,
            'stops': [
                {
                    'name': s.name,
                    'type': s.stop_type.value,
                    'elapsed_hours': round(s.elapsed_hours, 2),
                    'duration_hours': round(s.duration_hours, 2),
                    'odometer': round(s.odometer, 1),
                    'notes': s.notes,
                    'hazmat_note': s.hazmat_note,
                }
                for s in plan.stops
            ],
            'daily_logs': [
                {
                    'date_label': log.date_label,
                    'day_index': log.day_index,
                    'from_location': log.from_location,
                    'to_location': log.to_location,
                    'total_miles': log.total_miles,
                    'cargo_type': log.cargo_type,
                    'hazmat_annotations': log.hazmat_annotations,
                    'entries': [
                        {
                            'status': e.status.value,
                            'start_hour': round(e.start_hour, 4),
                            'end_hour': round(e.end_hour, 4),
                            'location': e.location,
                            'duration': round(e.duration, 4),
                            'note': e.note,
                        }
                        for e in log.entries
                    ],
                    'remarks': log.remarks,
                    'hours_summary': {
                        k.value: round(v, 2)
                        for k, v in log.hours_by_status.items()
                    },
                    'total_hours_check': round(log.total_hours, 2),
                }
                for log in plan.daily_logs
            ],
        }

        return Response(response, status=status.HTTP_200_OK)


class GeocodeView(APIView):
    def get(self, request):
        q = request.query_params.get('q', '')
        if not q:
            return Response({'error': 'q parameter required'}, status=400)
        coords = geocode_location(q)
        if coords:
            return Response({'lat': coords[0], 'lon': coords[1], 'query': q})
        return Response({'error': 'Location not found'}, status=404)
