# sphinx-go

A Sphinx domain for documenting Go APIs.

## Usage

Install using pip:

```
pip install sphinx-go
```

Enable the extension in your `conf.py`:

```py
extensions = ['sphinx_go']
```

Document a package and its objects with the `go` directives:

```rst
.. go:package:: shapes

.. go:type:: Polygon struct

   A shape with straight sides.

   .. go:field:: Vertices []Point

      The vertices, in order.

   .. go:method:: Contains(p Point) bool

      :param p: The point.
      :return: Whether the polygon contains the point.

.. go:func:: NewPolygon(vertices ...Point) (*Polygon, error)

.. go:const:: MaxSides = 100

.. go:var:: Unit Polygon
```

See [`tests/roots/test-basic/index.rst`](https://github.com/djungelorm/sphinx-go/blob/main/tests/roots/test-basic/index.rst) for more examples.

## Directives

- `go:package`: sets the package of the directives and references that follow, and is the target of references to the package. Add `:no-index:` to set the package without a target.
- `go:type`, `go:func`, `go:const` and `go:var`: an object of the package.
- `go:method` and `go:field`: a member of the type whose `go:type` directive holds it.

Each signature starts with the object's name. The rest of the signature is shown as written. Document parameters with `param` and the result with `return` and `rtype`.

## Roles

Reference an object with `go:pkg`, `go:type`, `go:func`, `go:meth`, `go:const`, `go:var` or `go:field`:

```rst
:go:type:`Polygon`, :go:meth:`Polygon.Contains`, :go:func:`~shapes.NewPolygon`
```

A reference names an object within the current type, within the current package, or in full. A leading `~` shows only the last part of the name. The `any` role also finds Go objects.

## License

Apache 2.0
