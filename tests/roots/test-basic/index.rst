Go Examples
===========

.. go:package:: shapes

.. go:type:: Point struct

   A point in the plane.

   .. go:field:: X float64

      The x coordinate, in meters.

   .. go:field:: Y float64

      The y coordinate, in meters.

.. go:type:: Polygon struct

   A shape with straight sides.

   .. go:field:: Vertices []Point

      The vertices, in order.

   .. go:method:: Area() float64

      :return: The area, in square meters.

   .. go:method:: Contains(p Point) bool

      :param p: The point.
      :type p: Point
      :return: Whether the polygon contains the point.
      :rtype: bool

.. go:type:: Shape interface

   A shape with an area, such as a :go:type:`Polygon`.

.. go:type:: Pair[T any] struct

   Two values of the same type.

.. go:func:: NewPolygon(vertices ...Point) (*Polygon, error)

   A polygon with the given vertices. Its area is :go:meth:`Polygon.Area`.

   :param vertices: The vertices, in order.

.. go:func:: Max[T cmp.Ordered](a, b T) T

.. go:const:: MaxSides = 100

   The most vertices of a :go:type:`Polygon`, as in :go:field:`Polygon.Vertices`.

.. go:var:: Origin Point

   The point at :go:field:`~shapes.Point.X` and :go:field:`Point.Y` zero.

.. go:package:: shapes/draw

.. go:func:: Fill(s shapes.Shape)

   Fills a shape from the :go:pkg:`shapes` package, such as :go:func:`shapes.NewPolygon`.
   :go:const:`MaxSides <shapes.MaxSides>` limits its vertices.
