# GeoSchelling Model (Polygons)

[![](https://img.youtube.com/vi/ZnBk_eSw0_M/0.jpg)](https://www.youtube.com/watch?v=ZnBk_eSw0_M)

## Summary

This is a geoversion of a simplified Schelling example. For the original implementation details please see the Mesa Schelling examples.

### GeoSpace

Instead of an abstract grid space, we represent the space using NUTS-2 regions to create the GeoSpace in the model.

### GeoAgent

NUTS-2 regions are the GeoAgents. Neighboring regions touch the region's border. An occupant is unhappy when more occupied neighbors have a different color than the same color. Unhappy occupants move to a randomly chosen empty region if one is available.

The model stops when all occupants are happy or every region is occupied. In a full map, the model still counts happy occupants before stopping.

## How to Run

To run the model interactively, run `solara run app.py` in this directory. e.g.

```bash
solara run app.py
```

Then open your browser to [http://127.0.0.1:8765/](http://127.0.0.1:8765/) and press the play button `▶`.
