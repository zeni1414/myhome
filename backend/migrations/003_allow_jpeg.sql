-- WebP를 만들지 못하는 브라우저(일부 iPhone 등)는 JPEG로 올린다.
update storage.buckets set allowed_mime_types = array['image/webp', 'image/jpeg'] where id = 'post-images';
